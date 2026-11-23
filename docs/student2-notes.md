# Student 2 study notes: Affine, Mono-alphabetic, Speed Test

Letters are numbers: **A = 0, B = 1, ..., Z = 25**. "mod 26" means "the remainder after
dividing by 26", which keeps every result between 0 and 25 (it wraps around like a clock).
Only letters are changed. Spaces, digits, punctuation, line breaks and upper/lower case
stay exactly where they were.

---

## 1. Affine cipher

**Key:** two numbers, `a` (the multiplier) and `b` (the shift).

- Encrypt: `C = (a x P + b) mod 26`
- Decrypt: `P = a^-1 x (C - b) mod 26`

Here `a^-1` is the **inverse of a mod 26**: the number with `a x a^-1 mod 26 = 1`.
We can't "divide by a" in mod 26 arithmetic, so we multiply by `a^-1` instead.

**Key rule in the app:** a and b must be whole numbers from 0 to 25, and a must be one of
1, 3, 5, 7, 9, 11, 15, 17, 19, 21, 23, 25. Numbers outside 0-25 are rejected with an
explanation, not quietly converted: 27 would behave exactly like 1, so the app asks for 1.

### Worked example: key a = 5, b = 8, word "HI"

Encrypt:

| Letter | P | 5 x P + 8 | mod 26 | Result |
|---|---|---|---|---|
| H | 7 | 43 | 17 | **R** |
| I | 8 | 48 | 22 | **W** |

So "HI" becomes "RW".

Decrypt:

1. Find a^-1: 5 x 21 = 105 = 4 x 26 + 1, so **a^-1 = 21**.
2. R = 17: 17 - 8 = 9, 21 x 9 = 189, and 189 mod 26 = **7 = H**.
3. W = 22: 22 - 8 = 14, 21 x 14 = 294, and 294 mod 26 = **8 = I**.

If C - b is negative (for example -8), keep going. At the end, add 26 until the number is
between 0 and 25. The step viewer says this in words.

---

## 2. Why a must be coprime with 26

"Coprime" means a and 26 share no common factor except 1. Since 26 = 2 x 13, a must be
**odd** and **not 13**.

In simple words: if a shares a factor with 26, the multiplication "folds" the alphabet,
and **two different letters land on the same ciphertext letter**. Take a = 2, b = 0:

- A (0) -> 2 x 0 = 0 -> **A**
- N (13) -> 2 x 13 = 26, and 26 mod 26 = 0 -> **A**

When the receiver sees "A", they can't tell whether it was A or N, so decryption is
impossible. In maths terms: a has no inverse mod 26 exactly when gcd(a, 26) is not 1.
That leaves 12 good values of a, and 12 x 26 = **312 possible keys**.

---

## 3. How the crack works (frequency analysis)

The idea: the affine cipher always turns the same plaintext letter into the same
ciphertext letter. So **letter frequencies survive encryption**. The most common
ciphertext letter is probably the encryption of the most common English letter.

Steps (these are the numbered cards on the Crack tab):

1. **Count** the letters of the ciphertext and find the two most frequent ones.
2. **Assume** they are the encryptions of two plaintext letters the student chooses.
   E and T is the usual choice, but any two different letters are allowed.
3. **Write two equations** from C = a x P + b and subtract them, so b disappears.
4. **Solve** for a, then put it back to get b. The app also tries all 312 keys to make
   sure nothing is missed.
5. **Read the previews.** The key whose preview looks like real words is the answer.

### Worked example with E and T

A paragraph encrypted with a = 5, b = 8. The most frequent ciphertext letters are
**C** (19%) and **Z** (16%). Assume E -> C and T -> Z. E = 4, T = 19, C = 2, Z = 25:

```
E -> C:   4a + b = 2   (mod 26)
T -> Z:  19a + b = 25  (mod 26)
subtract: (4 - 19) a = 2 - 25   ->   -15a = -23   ->   11a = 3   (mod 26)
```

- 11 has an inverse mod 26: 11 x 19 = 209 = 8 x 26 + 1, so 11^-1 = 19.
- a = 3 x 19 = 57, and 57 mod 26 = **5**.
- b = 2 - 4 x 5 = -18, and -18 + 26 = **8**.

The key is a = 5, b = 8.

**When it fails:** if the guess is wrong (for example T and E swapped), the app finds a
different key whose preview is nonsense, or no key at all. It then suggests swapping the
letters. The app also warns when the text is short (under 50 letters), because counts
are unreliable there, and when two letters are tied for a place, because the order is
then a guess.

---

## 4. Mono-alphabetic substitution

**Key:** a scrambled alphabet of 26 letters. Its 1st letter replaces A, its 2nd replaces
B, and so on.

```
Plain:  A B C D E F G H I J K L M N O P Q R S T U V W X Y Z
Key:    Q W E R T Y U I O P A S D F G H J K L Z X C V B N M
```

- Encrypt: find the letter in the top row and take the one under it. HELLO -> ITSSG.
- Decrypt: find the letter in the bottom row and take the one above it.

**Why the key must be a permutation** (every letter exactly once):

- If a letter appeared **twice**, for example Q under both A and K, then a ciphertext Q
  could mean A or K. Decryption becomes ambiguous.
- If a letter were **missing**, some ciphertext letter would have no plain letter above
  it, and the table couldn't be read backwards.

A permutation is exactly a one-to-one table, so it can always be undone. The number of
keys is 26! (about 4 x 10^26). That is far too many to try them all, but the cipher is
still broken easily by frequency analysis, because each letter always maps to the same
letter.

**Key rule in the app:** lower case and spaces are accepted (cleaned automatically).
Digits, punctuation, repeated letters, and keys that are too short or too long get a
message naming the exact problem, for example "too short: 25 letters (missing: M)".

---

## 5. How Speed Test builds a question

1. Pick a random selected cipher, ask the backend for a **random key**, and pick a short
   random word (CAT, MOON, ...).
2. **Encrypt** the word through the normal API. The answer comes back with its **steps**.
3. Keep only the steps marked `quizzable` (for affine: one step per letter).
4. Flip a coin:
   - **Step question:** pick one quizzable step and show its title, its input and its
     formula with the result hidden, e.g. `C = (5 x 7 + 8) mod 26 = ?`. The answer is
     the step's `output`.
   - **Final question:** ask for the whole ciphertext of the word, with the first
     letter's formula as a hint.
5. Answers are compared ignoring upper/lower case and spaces before or after the answer.
6. When the last question is checked, the result is saved **once** (one row per cipher,
   so the Dashboard can show accuracy per cipher). Leaving in the middle saves nothing.

Speed Test doesn't need to know how any cipher works. It only reads the steps, so it
works for every teammate's cipher too.

---

## 6. Questions a professor might ask

1. **Why can't a be 13 or any even number?**
   Those values share a factor with 26, so two letters encrypt to the same letter (e.g.
   a = 2 sends A and N both to A). Then a has no inverse and decryption is impossible.

2. **How many affine keys are there, and is that secure?**
   12 valid a values x 26 b values = 312. That is tiny: a computer, or even a person, can
   try them all. The Crack tab tries all 312 in an instant.

3. **How do you find a^-1?**
   With the extended Euclidean algorithm, or by trying the 12 candidates. For a = 5:
   5 x 21 = 105 = 4 x 26 + 1, so a^-1 = 21.

4. **What happens with spaces, digits and capital letters?**
   They are not encrypted. The cipher works on the letters only, then puts each result
   back in its original position with its original case. Everything else is copied
   unchanged.

5. **Why do you subtract the two equations in the crack?**
   Both equations contain the same b, so subtracting removes b and leaves a single
   equation in a. Solving it gives a, and putting a back gives b.

6. **What if the most frequent ciphertext letter isn't really E?**
   Then the equations give a wrong key (or none) and the preview is nonsense. The student
   swaps the letters or tries others (e.g. E and A). Short texts make this more likely,
   so the app warns about them.

7. **Mono has 26! keys, far more than affine. Why is it still weak?**
   Brute force is impossible, but each plaintext letter always becomes the same
   ciphertext letter. So letter frequencies, common words (THE) and double letters still
   show through, and frequency analysis breaks it.

8. **Is the affine cipher a special case of mono-alphabetic?**
   Yes. Every affine key produces a fixed 26-letter substitution table (the Key summary
   table in the app). So affine is a mono-alphabetic cipher whose table is generated
   from just two numbers. Caesar is the special case a = 1.
