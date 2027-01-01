# GanthGobhi | Phase 3 Hinglish guide

## Ek actual recommendation samjho

Option 19 mein U0001 choose karo. Pehla result V2959 hai. Explain command mein V2959 likho. Content ka contribution 0.15980, item KNN ka 0.27560, user KNN ka 0.08491, ALS ka 0.06523 aur popularity ka 0 tha. Total 0.58554 aaya. Sabse strong signal co-watch tha. Iska matlab 58.55% watch chance nahi hai.

Hybrid engine alag models ke candidates ko ek list mein laata hai. Pehle watched aur disliked videos hatate hain. Har unique video ko ek baar rakhte hain. Phir scores combine karke ranking banate hain.

## Teen strategies

1. Weighted fusion mein har model ke retained scores ko 0 se 1 ke beech scale karte hain. Phir har score ko uske weight se multiply karke jodte hain.
2. Reciprocal rank fusion ya RRF position use karta hai. Rank 1 ko zyada aur rank 20 ko kam importance milti hai. Jab models ke score scales alag hon tab ye useful hai.
3. Adaptive fusion mein history ke hisaab se weights badalte hain. Kam history mein content aur popularity ko zyada importance milti hai. Active users ke liye collaborative evidence ka role badhta hai.

## Khud experiment karo

Option 19 mein U0001 lo. Compare chalao, phir preset mein Discovery-focused select karo. Purani aur nayi positions dekho. Diversity ko 0.4 aur exploration ko 0 karke comparison karo. Reset se initial balanced settings wapas aati hain. Export se JSON save hota hai.

Option 20 mein U0001 lo. Dislike command mein V2959 select karo. Pehle rank par V2586 aa jayega. V2959 session se exclude hota hai aur similar text ki affinity kam hoti hai. Exit ke baad session khatam ho jaata hai.

Video platforms mein candidate retrieval, ranking, exploration aur feedback jaise general ideas useful hote hain. Is project ke weights aur rules local experiments hain. Kisi platform ka private algorithm yahan reproduce nahi kiya gaya.

## 20 interview questions aur answers

### 1. Hybrid recommendation ki zarurat kyun hoti hai?
Content features naye video ko samajh sakte hain. Collaborative evidence doosre users ka behaviour capture karta hai. Hybrid in dono signals ko ek hi candidate par combine kar sakta hai.

### 2. Candidate generation aur ranking ka role kya hai?
Candidate generation catalogue ko manageable shortlist mein badalta hai. Ranking us shortlist ko order karti hai. Agar relevant video shortlist se bahar hai toh reranking bhi use recover nahi kar sakti.

### 3. Duplicate recommendations kaise rokte hain?
Har candidate ko unique video ID ya catalogue index se join karte hain. Ek video teen models mein aaye toh uske teen contributions honge aur output mein ek row hogi.

### 4. Raw scores seedhe kyun nahi jodte?
ALS dot product, cosine aur engagement ki ranges alag hoti hain. Badi numerical range wala signal bina intention dominate kar sakta hai. Per-source scaling is problem ko reduce karti hai.

### 5. Constant aur missing score ka kya karte hain?
Max aur min equal hon toh division skip hoti hai. Constant positive list mein sabhi retained candidates ko ek milta hai. Missing ya invalid signal zero contribute karta hai.

### 6. Weight zero karne ka kya effect hai?
Model voting aur candidate union se bahar ho jaata hai. Baaki active weights ko dobara normalize karte hain. Agar koi enabled model evidence na de toh popularity emergency fallback hai.

### 7. RRF kab useful hai?
Jab model ke ranks reliable hon lekin scores comparable na hon. Is implementation mein rank r ko 61/(60+r) milta hai. Model weight decide karta hai ki ye position final result ko kitna affect karegi.

### 8. Adaptive thresholds ka example kya hai?
Selected boundaries 8, 30 aur 45 hain. Teen interactions par content multiplier 2 hai. Pachaas interactions par item KNN multiplier 1.3 hai. In multipliers ke baad weights fir normalize hote hain.

### 9. Cold start kaise handle hota hai?
NEW user ki watch history nahi hoti. Preferred category de toh us category ka average text vector query ban sakta hai. Blank chhodne par broad popularity available hai.

### 10. Naya video discover kaise hoga?
Metadata similarity se wo candidate pool mein aa sakta hai. Paanch se kam observations par adaptive content weight double hota hai. Exploration recent aur low-exposure candidates ko extra chance deta hai.

### 11. Exploration versus exploitation kya hai?
Exploitation known preference ke according best score use karta hai. Exploration less-exposed content ko chance deta hai. Bahut zyada exploration immediate relevance gira sakta hai, isliye separate control diya gaya hai.

### 12. MMR kaise kaam karta hai?
Har step par relevance aur already selected list se redundancy dono consider karte hain. Same category aur same creator pe penalty zyada hai. Diversity control zero karne par original score order milta hai jab exploration bhi zero ho.

### 13. Coverage aur diversity ka difference?
Coverage sabhi users ki combined reach hai. Diversity ek user ki list ke andar variation hai. RRF ka coverage 81.82% tha, lekin individual lists bahut single-category thi.

### 14. Novelty bits mein kyun hai?
Rare item ki training probability chhoti hoti hai. Negative log base 2 use karne se rare item ka novelty score bada hota hai. Smoothing se zero counts bhi finite rehte hain.

### 15. NDCG ko primary metric kyun choose kiya?
User usually pehle results dekhta hai. NDCG early relevant hits ko zyada credit deta hai aur ideal order se normalize karta hai. Phir bhi coverage aur diversity alag report karni chahiye.

### 16. Validation winner aur test winner alag kyun ho sakte hain?
Time ke saath history length aur available signals change hote hain. Yahan adaptive validation mein aage tha aur RRF test mein. Test dekhkar default badalna test leakage ka source hota.

### 17. Paired bootstrap kya estimate karta hai?
Har user ke liye do models ka metric difference lete hain. Same user pairs ko baar-baar replacement ke saath sample karke average difference ka interval nikalte hain. Ye fitted models aur given users ki uncertainty dikhata hai.

### 18. Prediction cache safe kaise rakha?
Validation cache sirf ek function call mein raha. Usmein usi cutoff ke training model predictions the. Final testing ke liye naya model fit hua aur validation cache reuse nahi hua.

### 19. Feedback loop ka risk kya hai?
Agar ek topic zyada dikhaya jaaye toh usi topic se zyada feedback milega. Model ise strong preference maan sakta hai. Exposure logs, controlled exploration aur diverse candidates se risk investigate kar sakte hain.

### 20. Live feedback ke baad kaunsa model update hota hai?
Content query aur exclusions turant change hote hain. KNN graphs, popularity aur ALS training state fixed rehti hai. Unhe update karne ke liye approved interaction history par alag training process chahiye.
