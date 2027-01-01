# Examples

## The same wish, twice

> щас там просто галочка и всё, как будто в банке

**Flat.** Precise, and it gives a correct, forgettable page:

```text
Create a booking confirmation page. Requirements: green check icon, 3 blocks, date, time,
address, map 400x300, button "Cancel". Max 2 colours. No animations. Tests must pass.
```

**Living.**

```text
Build the page a customer sees after booking a table.

"щас там просто галочка и всё, как будто в банке"

The point: they have just decided to spend an evening with us. The page should feel like the
owner looked up and nodded. The day, the time and how to find the door are clear at one glance,
also outside at night on a phone. The worry: it must not turn into an advertisement.
The rest is yours.

Where to look: the menu page has the right tone. Bookings come from src/booking/.
Must stay whole: the confirmation mail and its link.
Done when a booking on a small phone ends here with the right data, cancelling works from
here, you looked at it on a phone and a desktop width yourself, and the tests pass.
```

## A repair: fact and taste kept apart

```text
Two things in the export.

A bug: the file of a large order ends in the middle of a line, seen with order 1182. Find the
cause first and look whether any other export has it.

A taste: "открываю и сразу хочется закрыть". The accountant should find the total within
a second and the unusual rows right after it. How is yours.

Done when the cause is written down in one sentence, order 1182 exports whole, a check
catches a cut file, and you opened the new file yourself beside the old one.
```
