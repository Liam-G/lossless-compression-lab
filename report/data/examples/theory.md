**Real data: 4,096 bytes of the enwik8 'Anarchism' article, before and after xz.**

```text
text:  "'''Anarchism''' originated as a term of abuse first used against early ["
bytes: 27 27 27 41 6e 61 72 63 68 69 73 6d 27 27 27 20 6f 72 69 67 69 6e 61 74 …

most frequent bytes:
  ' '     425 times   p = 0.104   −log₂ p = 3.27 bits
  't'     292 times   p = 0.071   −log₂ p = 3.81 bits
  'e'     268 times   p = 0.065   −log₂ p = 3.93 bits
  'a'     259 times   p = 0.063   −log₂ p = 3.98 bits
  'i'     254 times   p = 0.062   −log₂ p = 4.01 bits
  'o'     251 times   p = 0.061   −log₂ p = 4.03 bits

H0 of the text      = 4.994 bits/byte  -> at best 2,557 bytes with an order-0 coder
xz output           = 2,064 bytes, its H0 = 7.903 bits/byte (close to 8: almost random)
xz output, bytes:     fb d4 2b 15 5e ff 51 c0 36 f1 7b 3f e0 4e 33 17 ba 64 ab a0 96 e9 d0 e0 …
```
