# How to read the FMEA

[`fmea.csv`](fmea.csv) lists 12 ways this drone can fail.

- **Severity:** 1 no effect, 5 mission lost, 8 crash, 9 crash with possible injury or fire, 10 serious injury likely.
- **Occurrence:** 1 very unlikely, 5 occasional, 10 almost certain. These are judgement, because there is no test history.
- **Detection:** 1 always noticed in time, 5 sometimes, 10 not noticed.
- **RPN** = severity x occurrence x detection. It helps to order the work. It is not a probability. Look at every row with severity 9 or 10, whatever its RPN.

The highest is **F02, softening of the motor mount (270)**. Test B5 comes before any flight for that reason. "simulated" and "estimated only" mean that no hardware test exists. The column `test` refers to the [bench plan](bench_test_plan.md).

Have someone qualified review this list before a build. It can miss things.
