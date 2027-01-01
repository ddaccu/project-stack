# One task for Codex, from the written brief to a checked result. Nobody relays messages, nobody polls.
#   powershell -File tools/step.ps1 -Name lamp_shop
#   powershell -File tools/step.ps1 -Name lamp_shop -Resume -Seen .work/seen.md     one list of remarks, same chat
#   powershell -File tools/step.ps1 -Name lamp_shop -Resume                            it was cut off, go on
# Reads docs/tasks/ready/<name>.md. Codex builds and commits, then tools/check.py runs once and a red one goes back once.
# Way back: the git tag before/<name>. Everything of a run lies in .work/step_<name>/.
# The builder works in its workspace sandbox with automatic review of anything beyond it.
param([Parameter(Mandatory)][ValidatePattern('^[\w-]+$')][string]$Name, [switch]$Resume, [string]$Seen = "",
    [ValidateSet("low","medium","high","xhigh")][string]$Effort = "high", [int]$Repairs = 1)
$ErrorActionPreference = "Stop"
$project = Split-Path -Parent $PSScriptRoot
Set-Location $project
$OutputEncoding = New-Object Text.UTF8Encoding $false
[Console]::OutputEncoding = $OutputEncoding
$brief = "docs/tasks/ready/$Name.md"
$closed = "docs/tasks/done/$Name.md"
$out = "$project\.work\step_$Name"
[void](New-Item -ItemType Directory -Force $out)
$used = New-Object Collections.ArrayList
if ($Seen) { if (-not $Resume) { throw "-Seen goes with -Resume." }; $words = Get-Content -LiteralPath $Seen -Raw -Encoding UTF8 }

# The Codex app updates itself, also in the middle of a step, and the old folder is gone then. Ask before every call.
function Get-Codex {
    if ($env:CODEX) { return $env:CODEX }
    $onPath = Get-Command codex -ErrorAction SilentlyContinue
    if ($onPath) { return $onPath.Source }
    foreach ($try in 1..20) {
        $app = Get-AppxPackage OpenAI.Codex | Sort-Object { [version]$_.Version } | Select-Object -Last 1
        if (-not $app) { break }
        $exe = "$($app.InstallLocation)\app\resources\codex.exe"
        if (Test-Path -LiteralPath $exe) { return $exe }
        Start-Sleep -Seconds 15
    }
    throw "Codex was not found. Install the app or the command line, or set the environment variable CODEX."
}
function Get-Changes { @(& git -c core.quotepath=false status --porcelain) }

function Invoke-Builder([string]$Stage, [string]$Task, [string]$Thread) {
    $file = "$out\$Stage.jsonl"
    $flags = @("exec","-C",$project,"--approve-for-me","--effort",$Effort,"--json","-o","$out\$Stage.md")
    if ($Thread) { $flags += @("resume",$Thread) }
    $codex = Get-Codex
    $clock = [Diagnostics.Stopwatch]::StartNew()
    # Programs talk on stderr. Windows PowerShell must not take that for a failure.
    $ErrorActionPreference = "Continue"
    $Task | & $codex @flags "-" 2> "$out\$Stage.err" | Out-File $file -Encoding utf8
    $code = $LASTEXITCODE
    $ErrorActionPreference = "Stop"
    $lines = @(Get-Content $file -Encoding utf8)
    $events = @($lines | Where-Object { $_ -match '^\W*\{"type":\s*"(thread\.started|turn\.completed)"' } | ForEach-Object { $_.TrimStart([char]0xFEFF) | ConvertFrom-Json })
    foreach ($turn in $events | Where-Object { $_.type -eq "turn.completed" }) {
        [void]$used.Add([pscustomobject]@{ stage=$Stage; minutes=[math]::Round($clock.Elapsed.TotalMinutes,1)
            fresh=$turn.usage.input_tokens - $turn.usage.cached_input_tokens; cached=$turn.usage.cached_input_tokens; output=$turn.usage.output_tokens })
    }
    $id = ($events | Where-Object { $_.type -eq "thread.started" } | Select-Object -First 1).thread_id
    if ($id) { $id | Out-File "$out\thread.txt" -Encoding ascii } else { $id = $Thread }
    if ($code -ne 0) {
        $why = (($lines | Where-Object { $_ -match '"type":\s*"(error|turn\.failed)"' }) + @(Get-Content "$out\$Stage.err" -Tail 5)) -join "`n"
        $kind = if ($why -match "usage limit|rate.?limit|quota|\b429\b|limit (has been |was )?reached") { "LIMIT. Go on later with -Resume." } else { "Codex stopped at '$Stage'." }
        throw "$kind`n$why"
    }
    $id
}
function Test-Gate([string]$Round) {
    $ErrorActionPreference = "Continue"
    & python tools/check.py --since "before/$Name" 2>&1 | Out-File "$out\gate_$Round.log" -Encoding utf8
    $LASTEXITCODE -eq 0
}

# Two steps in one folder would write over each other.
$lock = "$project\.work\step_running.txt"
$me = Get-Process -Id $PID
if (Test-Path $lock) {
    $other = (Get-Content $lock -Raw).Trim() -split " "
    $alive = Get-Process -Id $other[0] -ErrorAction SilentlyContinue
    if ($alive -and "$($alive.StartTime.Ticks)" -eq $other[1]) { throw "BUSY. Another step is running here: $($other[2])" }
}
# A person uses this computer meanwhile. Everything started from here inherits the lower priority.
$me.PriorityClass = "BelowNormal"
"$PID $($me.StartTime.Ticks) $Name" | Out-File $lock -Encoding ascii
try {
    $finish = "Follow AGENTS.md. Work to the end without asking. One commit per topic. When it is finished, add '## Result' to the task, move it to $closed " +
        "and commit that too. Run only the check of what you changed, the full check runs right after you. Never use --no-verify. If something is stuck, finish the rest and name it."
    if ($Resume) {
        & git rev-parse --verify -q "before/$Name" | Out-Null
        if ($LASTEXITCODE -ne 0 -or -not (Test-Path "$out\thread.txt")) { throw "There is no earlier run of $Name to resume." }
        $thread = (Get-Content "$out\thread.txt" -Raw).Trim()
        if ($Seen) {
            $thread = Invoke-Builder "remarks" "Somebody looked at $Name. Repair what follows, the worst first. If a remark is wrong, say why instead of building it. Look at your own result again before you end. $finish`n`n$words" $thread
        } elseif (Test-Path $brief) {
            $thread = Invoke-Builder "continue" "You were cut off while building $brief. Look at git log and git status, then finish it. $finish" $thread
        }
    } else {
        if (-not (Test-Path $brief)) { throw "There is no $brief. Write the brief first, skill living-brief." }
        & python tools/verify_docs.py
        if ($LASTEXITCODE -ne 0) { throw "The brief is not ready. The lines above say why." }
        $foreign = @(Get-Changes | Where-Object { $_ -notmatch ' docs/' })
        if ($foreign) { $foreign; throw "Unfinished work lies in the folder. Commit it or wait for whoever is building." }
        if (Get-Changes) {
            & git add docs; & git commit -q -m "Brief: $Name"
            if ($LASTEXITCODE -ne 0) { throw "The brief could not be committed." }
        }
        & git tag -f "before/$Name" | Out-Null
        $thread = Invoke-Builder "build" "Build $brief. $finish" ""
    }
    for ($round = 0; ; $round++) {
        $passed = Test-Gate $round
        if ($passed -or $round -ge $Repairs) { break }
        $end = (Get-Content "$out\gate_$round.log" -Encoding utf8 -Tail 40) -join "`n"
        $thread = Invoke-Builder "repair_$round" "The full check of $Name failed. Repair the cause, never the check, and commit.`n`n$end" $thread
    }
    "STEP $Name. Check $(if ($passed) { 'passed' } else { 'FAILED, see .work/step_' + $Name + '/gate_' + $round + '.log' }). Way back: git tag before/$Name"
    "COMMITS"; & git log --format="  %h %s" "before/$Name..HEAD"
    if (Get-Changes) { "NOT COMMITTED"; Get-Changes }
    if (Test-Path $brief) { "NOT CLOSED. The task still lies in docs/tasks/ready/." }
    "THE BUILDER SAYS"; Get-ChildItem "$out\*.md" | Sort-Object LastWriteTime | Select-Object -Last 1 | Get-Content -Encoding utf8
    "NOBODY HAS LOOKED YET. Passing checks say nothing about whether it is good."
    $used | Format-Table -AutoSize | Out-String -Width 120
    if (-not $passed) { exit 1 }
} finally { Remove-Item $lock -ErrorAction SilentlyContinue }
