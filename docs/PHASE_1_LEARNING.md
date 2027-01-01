# GanthGobhi ka pehla recommendation engine

## Pehle ek example dekho

Menu mein 4 select karke U0001 enter karo. Comedy ka share 74.79% hai. Option 5 se recommendations dekho. Option 7 mein U0001 aur V2985 enter karo. Pet, bloopers aur comedy jaise words explain karte hain ki ye video upar kyun aaya.

## TF-IDF kya karta hai?

TF ka matlab term frequency hai. Ek video ke text mein koi word baar-baar aaye toh uska importance badhta hai. Hum logarithm lagate hain taaki repetition ka effect dheere badhe. IDF ka matlab inverse document frequency hai. Jo word bahut videos mein common hai usko kam importance milti hai. Isliye "bloopers" ek generic word se zyada useful ho sakta hai.

Har video ko numbers ki list, yaani vector, milta hai. Title, description, category aur tags combine hote hain. Sparse matrix sirf non-zero entries store karti hai. 5,000 videos ke saare pairs store karna zaroori nahi hai.

## User profile kaise banti hai?

80% watch aur like ka weight 0.80 + 0.50 = 1.30 hai. Share bhi ho toh 1.70. Skip ko -0.25 aur dislike ko -1 milta hai. Har video vector ko uske weight se multiply karke jodte hain. Phir vector ki length 1 karte hain. Isse direction user ki pasand dikhati hai.

Category table alag summary hai. Har category ke weights jodkar negative total ko zero karte hain. Phir total positive weight mein uska percentage nikalte hain. Simulated preference file se answers copy nahi hote.

## Cosine similarity aur ranking

Do vectors ki direction jitni similar ho, cosine score utna bada hota hai. Normalized vectors ke matching numbers multiply karke jodne se score milta hai. V2985 ka score lagbhag 0.799 hai. Iska matlab 79.9% watch probability nahi hai.

Pehle dekhe hue videos hata dete hain. Score ke order mein videos choose karte waqt pehle 10 mein ek topic ke 4 aur ek category ke 7 tak rakhte hain, agar alternatives available hain. Isliye lower score wala science video bhi list mein aa sakta hai. NEW user ke liye positive engagement se popular videos dikhte hain.

## Evaluation samjho

Option 9 model ko October 2025 se pehle ke events se dobara banata hai. October se December tak ka behaviour answer key hai. Agar training mein future likes aa jaate toh result misleading hota.

10 suggestions mein 2 relevant hon toh precision 20% hai. Agar total 5 relevant videos the toh recall 40% hai. Ye sirf samjhane ka example hai. Actual run mein precision 2.63% tha. NDCG pehle ranks par hits ko extra importance deta hai. Coverage batata hai ki sabhi lists mila kar catalogue ka kitna hissa recommend hua.

## Hybrid engine aage kaise banega?

Abhi hum video ke words dekhte hain. Collaborative filtering similar behaviour wale users ke interactions se naye suggestions de sakti hai. Future mein dono scores ko comparable scale par laakar weighted average test karenge. Naye video ke liye content useful rahega. Weight choose karne ke liye alag validation period aur final check ke liye untouched test period rakhenge.
