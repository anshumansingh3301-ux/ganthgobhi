# Instagram Insights

[Meta Business Suite training](https://business-auth.facebook.com/business/learn/lessons/meta-business-suite-inbox-insights?locale=en_GB) report export aur reach, comments, shares jaisi metrics document karti hai. Har account ka CSV ya XLSX option aur identical schema verify nahi hua. App dono tabular inputs padhta hai. PDF, screenshots, account archive aur password ki zaroorat nahi hai.

1. Apne authorized professional account mein Insights se Instagram content aur Reels filter karein. Export available ho to tabular file choose karein. Zarurat par authorized data ki local values-only CSV/XLSX banayein.
2. Creator Studio mein Instagram profile banayein. [Template](../frontend/public/Instagram.csv) ki synthetic practice rows alag blank profile mein use karein. Private data ke liye rows aur Example data column remove karein.
3. Stable Reel ID, Media ID ya permalink ko id se map karein. Long IDs text mein save karein. Rounded Excel IDs recover nahi hote. Caption → title, publication date → published. Date sirf metric reporting day ke liye hai. Lifetime export par daily date invent mat karein.
4. Views, plays, reach aur follows independent measures hain. Missing field ignore karein. Seconds → watch, hours → hours, average seconds → avg. Milliseconds ko pehle 1000 se divide karein. File limits aur date formats [YouTube guide](YOUTUBE_IMPORT_GUIDE.md) jaise hain. Preview ke baad Confirm import karein.
5. Sample mein 450 views aur 340 summed reach hai. Same viewer dono Reels dekh sakta hai. Unique account reach ke liye separately reported channel total use karein. Follows se net growth tabhi niklegi jab unfollows bhi ho. Shares, saves aur engagement per reach tabhi dikhenge jab denominator valid ho.

Roll back poori selected batch hataata hai. Profile & privacy se data export ya permanent delete kar sakte hain. Third-party analytics ko upload karne ka permission zaroor dekhein.
