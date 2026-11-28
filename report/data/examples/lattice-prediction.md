**Real data: six NOAA weather records, as stored and after routing each field to its own stream.**

```text
records (one per line):
  CAN05031301,19900101,TMAX,-20,,,C,
  CAN05031301,19900101,TMIN,-260,,,C,
  CAN05031301,19900101,PRCP,0,,,C,
  CAN05031301,19900101,SNOW,0,,,C,
  CAN05031301,19900101,SNWD,280,,,C,
  CAN05031301,19900101,TAVG,-140,,,C,

after splitting into field streams:
  field 1: CAN05031301 | CAN05031301 | CAN05031301 | CAN05031301 | CAN05031301 | CAN05031301
  field 2: 19900101 | 19900101 | 19900101 | 19900101 | 19900101 | 19900101
  field 3: TMAX | TMIN | PRCP | SNOW | SNWD | TAVG
  field 4: -20 | -260 | 0 | 0 | 280 | -140
  field 5:  |  |  |  |  | 

field 1 and 2 are now runs of one value; field 3 cycles through 6 codes; only field 4 varies
```
