# GanthGobhi • Hinglish interview practice

## 1. Why combine discovery and creator tools?

Viewer ko useful videos chahiye. Creator ko apne agle experiment ka evidence chahiye. Dono ka data alag rakha hai.

## 2. What is a recommendation system?

Pehle relevant candidates dhoondo, phir viewer aur situation ke hisaab se order decide karo.

## 3. Why keep a popularity baseline?

Popular list banana sasta hai. Isse compare karke personalization ka extra fayda aur cost samajh aata hai.

## 4. How does TF-IDF help?

Jo shabd kisi ek topic ko identify karte hain unhe zyada weight milta hai. Same meaning ke different words miss ho sakte hain.

## 5. What does cosine similarity measure?

Do vectors ek direction mein kitne hain ye check hota hai. Zero history mein fallback chahiye.

## 6. How does user KNN work?

Similar viewing history wale users se unseen videos milte hain. Common watches bahut kam ho to result shaky hai.

## 7. How does item KNN differ?

Videos ko co-watch history se compare karte hain. Ek baar similarities nikaal kar kai viewers ke liye use kar sakte hain.

## 8. Why implicit ALS?

Ratings kam milti hain. Watch signals se hidden preferences seekhte hain aur user aur item vectors ko baari baari update karte hain.

## 9. Does a missing interaction mean dislike?

Viewer ko video mila hi nahi hoga. Isliye missing aur explicit dislike alag hain.

## 10. What is factor dimension trading off?

Bada vector detail pakadta hai par memory aur overfit risk badhta hai. Validation par choose karo.

## 11. Why normalize signal scores?

Alag algorithms ke marks alag scale par hain. Normalize karne se weights ka meaning better hota hai.

## 12. How does reciprocal rank fusion work?

Har list mein top position ko zyada contribution milta hai. Raw scores ka scale same hona zaroori nahi.

## 13. What does adaptive blending change?

Naye user aur regular user ke signals alag hote hain. Mix badal kar fixed weights se compare karo.

## 14. What is an embedding?

Title ka compact number vector banta hai. Similar meaning se relevant candidates milte hain, views ki guarantee nahi.

## 15. How do transformers help here?

Word ka meaning aas-paas ke words se samajh kar poore sentence ka vector banate hain.

## 16. Why two MiniLM encoders?

Hindi aur English search ka comparison possible hai. Query aur video ke vectors same model se banao.

## 17. How are stale embeddings avoided?

Model version ya title badle to purana vector reuse nahi hona chahiye. Fingerprint isi liye hai.

## 18. When does a GPU help?

Bade batches GPU par fast ho sakte hain. Chhoti request mein loading aur transfer ka kharcha bhi measure karo.

## 19. What happens under memory pressure?

GPU memory kam padne par chhota batch try hota hai. Zaroorat pade to CPU fallback milta hai.

## 20. What changes in Lite mode?

Lite words ke tukdon ko hash karta hai. Downloads chhote hain lekin semantic quality ko same mat samjho.

## 21. Why separate retrieval and ranking?

Pehle shortlist se computation bachta hai. Jo item shortlist mein hi nahi aaya usko ranker top par nahi la sakta.

## 22. What is candidate recall?

Final order se pehle kitne relevant items mile ye measure hai. Yahan roughly 44 percent mile.

## 23. Why LightGBM LambdaMART?

Tree model multiple features ke combinations samajhta hai. Top results ka order improve karne wali swaps important hain.

## 24. What is a query group?

Ek user ke ek time par candidates ko ek group banao. Do logon ke scores ko ek list mein train karna galat hai.

## 25. How were hyperparameters selected?

Validation mein do tree counts aur chaar pool settings compare hui. Final test se pehle 30 aur 200 lock hue.

## 26. What is cold start?

Naye user ke paas clicks nahi hote. Interests aur metadata se start karte hain, phir zero-history result separately check karte hain.

## 27. How can feedback loops emerge?

Jo baar baar dikhega usko clicks milne ke chances badhenge. Impressions log karo aur controlled exploration try karo.

## 28. How is interest drift detected?

Recent aur purane interests ke proportions compare karte hain. Ek random click par poora feed nahi palatna chahiye.

## 29. Why distinguish session and long-term preference?

Aaj exam video dekhna permanent hobby nahi hai. Short-term aur long-term interests ko alag weight do.

## 30. How do you measure diversity?

Top ten ke pairs mein different categories ka share dekho. Creator aur meaning ki variety bhi check karo.

## 31. What is Precision@10?

Top ten mein do relevant hain to precision 20 percent hai. Relevance rule clear hona chahiye.

## 32. What is Recall@10?

Paanch relevant items mein se do mile to recall 40 percent hai.

## 33. What is NDCG@10?

Top position ka hit zyada valuable hai. Actual list ko ideal order ke against normalize karte hain.

## 34. What is hit rate?

Aadhi queries mein kam se kam ek hit mila. Isse har video ki accuracy 50 percent nahi hoti.

## 35. What is coverage?

Catalogue ka kitna hissa logon ko dikha ye dekho. Achha ranking score hone par bhi wahi videos repeat ho sakte hain.

## 36. Why use chronological splits?

Aaj predict karte waqt kal ki information available nahi thi. Training mein bhi time boundary follow karo.

## 37. Where else could leakage occur?

Sirf rows split karna enough nahi. Features aur candidates bhi future data se ban gaye to leakage hoga.

## 38. Did the learned ranker win?

Point score thoda better tha. Interval zero cover karta hai aur coverage giri, isliye winner declare nahi kiya.

## 39. Why keep MovieLens separate?

Rating kitni galat thi aur top ten kitna useful tha do alag questions hain.

## 40. What does FastAPI handle?

Request data check hota hai, user verify hota hai aur phir correct service call hoti hai.

## 41. How does refresh rotation work?

Refresh ke baad purana token invalid ho jata hai. Actual token ki jagah digest store hota hai.

## 42. How is account isolation maintained?

Sirf UI mein hide karna kaafi nahi. Server par owner check aur doosre account se regression test zaroori hai.

## 43. When would you choose PostgreSQL?

Local demo mein SQLite simple hai. Multiple writers aur role control ke liye PostgreSQL useful hai.

## 44. How do imports avoid double counting?

Same video aur same dates ko dobara add nahi karte. Total row alag rakhte hain.

## 45. How does the frontend manage state?

Server data aur screen settings alag rakhe hain. Logout par purana account data clear hota hai.

## 46. What is the WebSocket fallback?

Live connection band ho to normal API se current data mil sakta hai. Events miss hone ka risk monitor karo.

## 47. Why use a multi-stage frontend image?

Build ke liye Node chahiye. Runtime mein Nginx compiled files serve karta hai. Docker runtime test abhi pending hai.

## 48. How would you scale this design?

Load badhne par model workers alag karo, cache coordination share karo aur slowest requests measure karo.

## 49. What protects creator privacy?

Files local rehti hain aur OAuth tokens profile export se bahar hain. Public hosting se pehle aur controls chahiye.

## 50. What would you validate before release to real users?

Real launch se pehle permissions, device tests, backups, load aur security verify karo. Synthetic results ko live success mat bolo.
