**Real data: 32 bytes of Wikipedia through the division chain (the project's own code).**

```text
input (32 bytes):  "'''Anarchism''' originated as a "
as one integer N = 17709379062402243716179307338370106920042747562282895486679740946935470645536
(254 bits)

step  δ        D (factorised)                          n after the step
   1   -1382   2·3^2·13·19·31·43·149·173               115923465194866451625838848585334101162214233875713000609953077239
   2   +7577   2^4·3·7·17^2·31·59·97·163               41282043803976372407279899240997768916028919421760891
   3   +5949   2^3·5·23·31·41·43·71·137                84407384076745914012558035493616178409967
   4   -9733   2·3·19·47·131·139·197·229               19177408853098226959550085419
   5   +3511   2·3·5·47·67·113·149·157                 76794770638830091

decoder: start from 76794770638830091, apply x = D·x − δ backwards -> "'''Anarchism''' originated as a "
identical: True

bits removed by the 5 divisions: 197; bits to store the δ alone: 71; exponents: extra.
```
