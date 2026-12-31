# Data licences

The MIT licence in this repo covers the code only.

All five tables come from the UCI Machine Learning Repository. Each page says: "This dataset is licensed under a Creative Commons Attribution 4.0 International (CC BY 4.0) license." All pages were read, and all files downloaded from the site's own download links, on 2026-12-31.

| Table | Page | Used for |
|---|---|---|
| Adult, by Barry Becker and Ronny Kohavi | https://archive.ics.uci.edu/dataset/2/adult | design and demo |
| Bank Marketing, by S. Moro, P. Rita and P. Cortez | https://archive.ics.uci.edu/dataset/222/bank+marketing | design |
| Default of Credit Card Clients, by I-Cheng Yeh | https://archive.ics.uci.edu/dataset/350/default+of+credit+card+clients | design |
| Diabetes 130-US Hospitals for Years 1999-2008, by John Clore, Krzysztof Cios, Jon DeShazo and Beata Strack | https://archive.ics.uci.edu/dataset/296/diabetes+130-us+hospitals+for+years+1999-2008 | test |
| Census-Income (KDD) | https://archive.ics.uci.edu/dataset/117/census+income+kdd | test |

**In this repo:** no rows and no values from any table. `src/oneofakind/example/counts.json` holds counts made from a 5% sample of Adult: how many mixes of values are about how rare, and on how many rows they appear. `study/` holds average scores.

Adult and Census-Income were drawn from US census surveys. All five tables were published without names. We looked at counts only and did not try to find anyone.
