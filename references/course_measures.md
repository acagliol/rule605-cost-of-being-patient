# Course liquidity measures, Set 5

Source: Barbara Rindi, *Market Structure and Information-Based Models*, course 21048, Empirics: liquidity metrics, academic year 2026-2027, Set 5. The formulas below are transcribed from the slides. Equation (1) is on the slide marked 1/35, equations (2) and (3) on 2/35, and equation (4) on 7/35. As printed, each summation covers the weight in the numerator only; the price term stands to the right of that fraction and carries a \(t\) index. Read that way, \(\sum w / W = 1\), and the display collapses to a single observation. The surrounding text defines \(W\) as the sum of the observation weights, so the measure being taught is the weighted average \(\sum_t w_t \cdot \text{spread}_t / W\). The formulas below keep the printed layout. Use the weighted-average reading in the essay.

## Duration-weighted quoted spread

\[
\text{Quoted Spread}_{d,i}
=
\frac{\sum_{t=1}^{T} w_{d,i,t}}{W_{d,i}}
\big(Ask\ Price_{d,i,t} - Bid\ Price_{d,i,t}\big)
\qquad (1)
\]

\(d\) is the day, \(i\) the security, and \(t\) a single intraday observation. \(T\) is the number of observations in day \(d\) for security \(i\). \(w_{d,i,t}\) is the time difference between quoted-spread observation \(t\) and observation \(t+1\), and \(W_{d,i} = \sum_{t=1}^{T} w_{d,i,t}\).

## Percentage quoted spread

\[
\%\ \text{Spread}_{d,i}
=
\frac{\sum_{t=1}^{T} w_{d,i,t}}{W_{d,i}}
\left(
\frac{Ask\ Price_{d,i,t} - Bid\ Price_{d,i,t}}{mid_{d,i,t}}
\right)
\qquad (2)
\]

\(mid_{d,i,t} = \frac{1}{2}(Ask\ Price_{d,i,t} + Bid\ Price_{d,i,t})\) is the spread midquote. The slide says % spread is preferable when comparing different securities. The weight \(w_{d,i,t}\) and the total \(W_{d,i}\) are those in (1).

## Share-weighted effective spread

\[
\text{Effective Spread}_{d,i}
=
\frac{\sum_{t=1}^{T} wq_{d,i,t}}{WQ_{d,i}}
\big(2(p_{d,i,t} - mid_{d,i,t})\big)
\times I_{d,i,t}
\qquad (3)
\]

The slide says \(p_{d,i,t}\) can be either the ask price or the bid price. \(I_{d,i,t}\) is an indicator taking values \(+1\) (\(-1\)) for buy (sell) orders and indicates the trade direction. \(wq_{d,i,t}\) is the number of executed shares, and \(WQ_{d,i} = \sum_{t=1}^{T} wq_{d,i,t}\).

## Share-weighted five-minute realized spread

\[
\text{Realized Spread}_{d,i}
=
\frac{\sum_{t=1}^{T} wq_{d,i,t}}{WQ_{d,i}}
\big(2(p_{d,i,t} - mid_{d,i,t+5minutes})\big)
\times I_{d,i,t}
\qquad (4)
\]

The share weight, the total \(WQ_{d,i}\), and the trade-direction indicator are those defined with (3). The midpoint is the midquote five minutes after \(t\).

## Difference from the Rule 605 fields

Rule 600, as summarized in `docs/data_dictionary.md`, defines the file’s spread fields as share-weighted averages over executions. The course quoted spread (1) weights each intraday observation by the time until the next quoted-spread observation. Rule 605 quoted spread, `ExctdOrderAvgQuotSprd`, is share-weighted at receipt for marketable orders and at first executability for midpoint-or-better orders, not duration-weighted, and it is empty for ordinary executable non-marketable orders. The course percentage quoted spread (2) applies that same duration weight to the quoted spread divided by the contemporaneous midquote. In the file the quoted field is the dollar NBBO width; the named percentage fields are `AvgEffctvSprdPct` and `AvgRealSprdPct*`, stored as decimals (`0.0345` means 3.45 percent), and the dictionary treats percentage spreads as the ones that can be compared across stocks. The course effective spread (3) is the share-weighted product of \(2(p - mid)\) and trade direction. `AvgEffctvSprd` and `AvgEffctvSprdPct` have the same category scope as quoted spread, so effective spread is not reported for order types `LNNNN` and `LNNYN`. The dictionary states that Rule 605’s sign convention matches the course form \(2D(P - M)\). The course realized spread (4) is the share-weighted five-minute statistic only, with the midquote at \(t+5\) minutes. Rule 605 realized spread is reported at 50 milliseconds, 1 second, 15 seconds, 1 minute, and 5 minutes (`AvgRealSprd50millisec`, `AvgRealSprd1sec`, `AvgRealSprd15sec`, `AvgRealSprd1min`, `AvgRealSprd5min`): for a buy, twice the execution price minus the later NBBO midpoint, and for a sell, twice the later midpoint minus the execution price. Effective spread minus realized spread is available only for categories that report both, and the two midpoints are not taken at the same decision time when execution is delayed.
