# Resolve Strategic and Focaldata source review

## Resolve Strategic

The [NSW 2023 comparison PDF](https://resolvestrategic.com/__static/778c380de8275a56b0a468d6d4ca91f2/nswelection-2023-accuracy-88-count.pdf?dl=1)
supports one historical Assembly poll. The report compares polls with a partial
election count. The parser reads only Resolve's own column for 14–19 March
2023. It checks both date rows, takes the decimal primaries and checks their
rounded versions, then reads the optional-preference 2PP, sample and survey
mode. Merged cells change the position of the numeric values between sections.
No election results or other firms' observations are imported.

The parser was checked in memory against the public PDF using the collector's
PDF decoder. The record remains **PROVISIONAL**. Publication time, weighting,
population and effective sample size are undisclosed in this table. Keep it
out of current polling and pre-election backtests without dated original
evidence. No current standalone NSW disclosure was identified in
[Resolve's news archive](https://www.resolvestrategic.com/news/).

For an authorised local copy, run the following from the checkout root.
The command prints one JSON record without network or database access.

~~~powershell
.venv\Scripts\python -m scrapers.resolve .local-data\resolve.pdf --url 'https://resolvestrategic.com/__static/778c380de8275a56b0a468d6d4ca91f2/nswelection-2023-accuracy-88-count.pdf?dl=1'
~~~

## Focaldata

No public NSW Assembly voting-intention release was identified. The
[polling and MRP page](https://www.focaldata.com/solutions/polling-mrp)
describes services. The [Australian Voice referendum research](https://www.focaldata.com/insights/bi-focal-9-australia-and-the-voice-referendum)
addresses a different ballot, including when broken down by state.
Leave automatic collection disabled. Use authorised manual intake if an
original state release becomes available and check its layout before adding
a dedicated parser.
