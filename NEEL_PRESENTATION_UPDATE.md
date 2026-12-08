# Bluebikes dashboard update for Neel

October 2026 official trip records. A trip is one ride, not one person. These figures use the current dashboard after the design-review fixes.

## Implemented improvements

1. The Plotly toolbar is hidden on every chart so titles stay readable.
2. The map says “Tap or hover a circle to see the station name.”
3. The weekday × hour heatmap is an average per calendar day, not a monthly total. October 2026 has five Thursdays, Fridays, and Saturdays, and four of every other weekday. The busiest cell is chosen from the unrounded average. Filters still limit which days appear.
4. A new net-flow chart shows trips in minus trips out. The Brigham Circle and Longwood table is under that chart.
5. A new line chart shows member and casual starts as a share of each group’s own trips, including hours with zero trips.

## Findings to use on the slides

**Busiest hour after normalizing:** Thursday at 5pm, **2,480.8 trips on an average Thursday**. Wednesday at 5pm is next, at 2,347.5. On weekends only, the peak is Saturday at 4pm, **1,529.2** trips on an average Saturday.

**Brigham Circle and Longwood.** Net flow is arrivals minus departures. Only trips with both a start station and an end station are counted. 833 trips are left out because a station name is missing.

| Station | Trips out | Trips in | Net |
|---|---:|---:|---:|
| One Brigham Circle | 1,498 | 1,439 | −59 |
| HMS/HSPH — Avenue Louis Pasteur at Longwood Ave | 1,679 | 1,689 | +10 |
| Brigham Circle — Francis St at Huntington Ave | 1,349 | 1,364 | +15 |
| Longwood Ave at Binney St | 2,849 | 3,572 | +723 |

Only One Brigham Circle loses bikes, and only slightly. The Longwood stations do not drain in these trip records. The largest drains are elsewhere, led by MIT Carleton St at Amherst St (−207).

**Member vs casual timing.** Members have a morning spike that casual riders do not: 7.9% of member trips start at 8am, versus 4.0% of casual trips. Both groups peak at 5pm (members 10.8%, casual 10.2%). Casual riding is heavier in the early afternoon (8.3% at 3pm versus 6.7% for members).

## Limitations

- This is trip history, not live dock availability.
- Net flow does not include bikes moved by rebalancing crews.
- A negative net flow is not the number of bikes left at a station.
- The hourly chart is each group’s share of its own trips, not a comparison of raw counts.
- The heatmap divides by calendar dates in the selected months. Selecting one rider type changes which trips are counted, not how many Mondays are in October.

## Screenshot paths

Before:

- `presentation_screenshots/before/before-01-stations.png`
- `presentation_screenshots/before/before-02-heatmap.png`
- `presentation_screenshots/before/before-03-map.png`

After:

- `presentation_screenshots/after/after-01-stations.png`
- `presentation_screenshots/after/after-02-heatmap.png`
- `presentation_screenshots/after/after-03-rider-hour.png`
- `presentation_screenshots/after/after-04-netflow.png`
- `presentation_screenshots/after/after-05-map.png`

Phone check:

- `presentation_screenshots/mobile/mobile-line.png`
- `presentation_screenshots/mobile/mobile-rider-hour.png`
- `presentation_screenshots/mobile/mobile-heatmap.png`

`after-04-netflow.png` is the final net-flow view. The table shows One Brigham Circle at −59, Avenue Louis Pasteur at +10, Brigham Circle at Francis St at +15, and Longwood Ave at Binney St at +723.
