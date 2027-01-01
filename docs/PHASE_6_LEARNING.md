# Phase 6 | Ranking ko kaise samjhein

Pehle videos ki shortlist banti hai. Phir learned model us shortlist ka order decide karta hai. Last step mein user ke mode ke hisaab se variety aur recent interest adjust hote hain. Menu 47 se U0997 ka feed dekhein, 48 par contribution aur 54 par alternate orders compare karein. Personal database inspect karne ki zarurat nahi hai.

[Training](LEARNING_TO_RANK.md) · [Features aur SQLite](FEATURE_ENGINEERING.md) · [Interest drift](INTEREST_DRIFT.md) · [Simulator](EXPLORATION_STRATEGIES.md)

## 25 interview questions aur answers

1. **Do stages kyun chahiye?** Har request par poore catalogue ke expensive features banana scale nahi karta. Retrieval recall protect karta hai, phir ranker limited items ki fine ordering karta hai. Is prototype mein retrieval abhi offline matrices scan karta hai.
2. **TF-IDF aur semantic search mein difference kya hai?** TF-IDF rare matching words ko weight deta hai. Embedding cosine similar meaning capture kar sakta hai. Dono candidate lists merge karne se exact terms aur paraphrases dono ko chance milta hai.
3. **User KNN aur item KNN kaise kaam karte hain?** Pehla similar histories wale users ke signals use karta hai. Doosra watched videos ke neighbours dhoondhta hai. Sparse new-user history dono ki reliability reduce karti hai.
4. **Implicit ALS ka signal kya hai?** Sparse user-item observations se alternating updates latent factors estimate karte hain. Dot product relative preference signal hai. Missing entry dislike prove nahi karti.
5. **RRF useful kyun hai?** Alag models ke raw score scales inconsistent ho sakte hain. Reciprocal rank fusion position se contribution nikalta hai, jisse ek unusually large raw score poora blend dominate nahi karta.
6. **Candidate recall kaise measure hota hai?** User ke retrieved future positives ko total eligible future positives se divide karte hain. 200 ka pool yahan 43.89% recover karta hai. Ranking stage missing items ko wapas nahi la sakti.
7. **Point-in-time feature kya hai?** Prediction ke moment par available facts se computed value hai. April ke prediction mein June ka popularity count include karna leakage hoga, chahe user ID remove kar di ho.
8. **Chronological cross-fitting kyun?** Training labels jis quarter se aaye hain usi quarter par fit kiye base scores optimistic ho sakte hain. Isliye har cutoff par earlier history fit hoti hai aur next quarter label supply karta hai.
9. **Query group ka role kya hai?** Same user aur cutoff ke candidates ek group hain. Group boundaries contiguous hone chahiye. Wrong boundaries par model unrelated users ke videos compare karega.
10. **Unknown item ko zero kyun nahi?** Video show hua tha ya nahi, original log se pata nahi lagta. Grade 1 sampled unknown ko grade 0 explicit rejection se separate rakhta hai. Sampling phir bhi bias la sakti hai.
11. **Logistic baseline kyun rakha?** Linear decision score ek interpretable reference hai. Agar more complex trees ka consistent benefit nahi milta to simpler scoring operationally useful ho sakti hai.
12. **LambdaMART kya karta hai?** Har query ke item pairs ke relative order ke gradients par boosted trees fit karta hai. High-ranked relevant item ki costly swap ko metric-weighted gradient zyada importance de sakta hai.
13. **LightGBM ka role kya hai?** Ye boosted decision trees ki implementation hai. Group sizes aur lambdarank objective dene par ranking train hoti hai. Is run mein 30 trees validation par select hue.
14. **NDCG aur Hit Rate alag kyun hain?** Hit Rate kisi ek relevant result ko count karta hai. NDCG rank position aur multiple hits ko discount ke saath measure karta hai, phir ideal list se normalize hota hai.
15. **Precision aur recall ka example?** Top ten mein do hits aur total eligible positives paanch hon to precision 20% aur recall 40% hai. Denominator change hone se dono alag errors highlight karte hain.
16. **Cold start kaise diagnose karein?** User history ko 0, 1, 3, 5, 10 tak truncate karke same future evaluate karein. Zero-history failure onboarding preferences aur fallback testing ki need dikhata hai.
17. **JS divergence kyun?** Ye recent aur old probability distributions ke beech symmetric gap hai. Smoothing rare categories ko handle karti hai. High gap ke saath repeated lead votes bhi chahiye.
18. **Time decay ka example?** 14-day half-life mein aaj ka weight 1, 14 din baad 0.5 aur 28 din baad 0.25 hoga. Recent preference jaldi change ho sakti hai aur old taste gradually fade hota hai.
19. **False shift kaise measure karein?** Known stable ya temporary scripts mein alert occurrence count karein. Yahan do negative controls mein zero standard alarms mile, par itne chhote sample se general reliability conclude nahi kar sakte.
20. **MMR ka trade-off kya hai?** Next selection par relevance se already selected results ki similarity penalty subtract hoti hai. Larger penalty se near-duplicates kam ho sakte hain aur marginally relevant items upar aa sakte hain.
21. **Exploration cost kya hai?** Simulator mein har round ke best expected reward aur selected expected reward ka gap regret hai. Real logs mein unshown items ke outcomes missing hote hain, isliye exact regret directly available nahi hai.
22. **Thompson Sampling ka update kya hai?** Success se Beta distribution ka pehla parameter badhta hai aur failure se doosra. Posterior draws uncertainty preserve karte hain jisse under-tested options ko opportunity milti hai.
23. **Gain aur contribution ka difference?** Gain aggregate training split improvement hai. Contribution ek particular row ka raw score explain karta hai. Bias aur saare contributions ka sum predict output ke equal test hota hai.
24. **Offline A/B ka uncertainty check kya hai?** Stable assignment se same user ek experiment mein same arm paata hai. User-level resampling repeated interactions ko independent maan lene se bachata hai. Interval zero cross kare to winner declare karna premature hai.
25. **Incremental profile ko reliable kaise rakhein?** Ledger transaction commit hone ke baad cached aggregate update hota hai. Revision mismatches aur late events replay trigger karte hain. Same timestamp par rebuild se equality aur rollback tests drift detect karte hain.
