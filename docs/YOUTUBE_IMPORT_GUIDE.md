# YouTube Studio import

[Official Advanced Mode guide](https://support.google.com/youtube/answer/9717005?hl=en-1) mein current report view export karna documented hai. File choices account aur view par check karein. Har view ke liye XLSX download confirm nahi hai.

1. Apne authorized channel ka video breakdown aur reporting dates select karein. Advanced Mode se current view export karein. ZIP mila to pehle extract karein. Individual table use karein. Chart totals ko videos ke saath append mat karein.
2. GanthGobhi mein permanent sign-in karein. Creator Studio → Profile → YouTube. Account timezone IANA name se set karein. Import → CSV template se practice kar sakte hain. Template mein do synthetic rows hain. Inko empty practice profile mein rakhein. Real import ke liye dono rows aur Example data column hata dein.
3. CSV UTF-8 or UTF-16 BOM, comma/tab/semicolon delimiter. XLSX ka pehla sheet values only. No formula, macro or external workbook. 5 MiB, 90 columns, 5,000 rows. Localized headings ko manually map karein. Decimal point aur ISO YYYY-MM-DD dates safest hain. Slash dates month first. ID as text rakhein.
4. Content ya Video ID → id. Video title → title. Optional description, tags, topic, category and format map karein. Video aur Short explicitly choose karein. Duration se automatically Short infer nahi hota. Publish timestamp aur reporting date alag hain. Reporting date daily row banati hai. Otherwise inclusive start/end select karein. Missing window ko unknown snapshot maana jata hai.
5. Watch time in hours → hours, minutes → minutes, seconds → watch. Average seconds → avg. MM:SS and HH:MM:SS valid. CTR 5 or 5% means five percent. XLSX percent format automatic hai. Raw decimal fractions ko percentage points mein convert karein. Blank missing hota hai.
6. Preview mein sample, mapped values aur errors dekhein. Confirm import transaction atomic hai. Sample expected 480 views, 7 hours, 6.8% weighted CTR. Same ID aur overlapping window poori batch block karega. Unknown window bhi conflict karta hai. Import history → Roll back se old batch hata kar replacement import karein.
7. Source breakdown ko source map karein. Ye separate table mein rahega. English Total row automatically separate hoti hai. Localized totals ko separate file mein Entire file contains channel totals se load karein. Date filters daily rows par available hain.

## Retention template

Detailed authorized curve ho tab hi use karein. Time seconds hai. Repeat views ke kaaran 100% se zyada possible hai. Example synthetic hai.

```csv
Video ID,Date,second,retention
sample01,2026-01-02,0,100%
sample01,2026-01-02,15,82%
sample01,2026-01-02,30,63%
```

[Download CSV](../frontend/public/YouTube.csv)
