# Phase 4 | Semantic recommendations in Hinglish

## Start here

Menu 26 mein “कॉलेज की ज़िंदगी” search karo. TF-IDF ko English catalogue mein Devanagari words nahi milte. Multilingual model query aur video text ko common vector space mein represent karne ki koshish karta hai. Top results mein category, title aur score dekho. Agar topic galat aaye toh high score bhi useful answer guarantee nahi karta.

**Neural network** numbers ke weighted combinations se patterns learn karta hai. Yahan hum pretrained model se inference karte hain. GanthGobhi ke videos par Transformer ko fine-tune nahi kiya gaya.

**Transformer** attention ke through sentence ke words ka context use karta hai. Token representations ko pool karne se 384 numbers ka text embedding milta hai. Cosine similarity vectors ki direction compare karti hai. Unit vectors ka dot product hi cosine hai.

**Vector retrieval** mein 5,000 embeddings ek matrix mein hain. Ek query ke liye 5,000 scores calculate karte hain. Vector database indexing, metadata filters aur persistence provide kar sakta hai. Is size par NumPy exact retrieval simple aur practical hai.

**GPU** parallel matrix operations accelerate karta hai. Training aur inference alag processes hain. Hum multiple titles ek batch mein encode karte hain. Existing vectors reuse hote hain, isliye ranking ke liye GPU compulsory nahi hai.

**User profile** watch completion, like aur share se positive signal leta hai. Skip aur dislike negative direction banate hain. 120 din mein interaction ka weight half hota hai. Multi-interest version teen leading categories ko alag rakhta hai aur square-root weighting ek category ka dominance reduce karti hai.

**Six-signal hybrid** semantic, text, item KNN, user KNN, ALS aur popularity ko combine karta hai. Har source ke scores ka scale alag hai. Weighted fusion normalized values use karti hai. RRF position dekhta hai. Adaptive fusion history ke saath weights adjust karti hai.

**Cold start** mein NEW user ki history nahi hoti. Popularity fallback se initial list milti hai. Search query ek explicit interest signal hai. Naye video ko metadata se vector mil sakta hai, chahe uspar interactions zero hon.

**Discovery** mein recent aur low-exposure videos ko limited bonus milta hai. Similar clips, repeated topics aur same creator ke liye penalty lagti hai. Agar relevant candidates kam hain toh category limit relax ho sakti hai. Diversity ko relevance ke saath read karo.

## 20 interview questions and answers

### 1. Keyword aur semantic search mein kya farq hai?
TF-IDF ke liye shared words useful hain. Semantic retrieval meaning ko vectors se approximate karta hai, isliye university campus aur college life jaisi phrases connect ho sakti hain.

### 2. Transformer pretrained kyun use kiya?
5,000 templated examples se language understanding train karna difficult hai. Pretrained encoder general language knowledge reuse karta hai. Domain-specific errors phir bhi possible hain.

### 3. Attention kya hai?
Attention token ke representation ko update karne ke liye surrounding tokens ka weighted context leta hai. Alag layers different relationships capture kar sakti hain.

### 4. Pooling ka purpose kya hai?
Sentence mein variable token count hota hai. Pooling token representations ko fixed-size vector mein convert karti hai jisse same retrieval matrix use ho sake.

### 5. Embeddings normalize kyun karte hain?
Unit length se vector magnitude ka effect kam hota hai. Dot product directly cosine deta hai aur ranking efficient ho jaati hai.

### 6. Cosine 0.8 ka matlab 80% probability hai?
Nahi. Ye directional similarity hai. Probability ke liye labelled outcomes aur calibration testing chahiye.

### 7. Exact search kab enough hai?
5,000 × 384 float32 values approximately 7.32 MiB leti hain. Ek query ka exact scan affordable hai. Large catalogue par approximate indexes ko recall aur latency ke saath compare karenge.

### 8. Cache stale kaise detect hota hai?
Har text ka SHA-256 fingerprint aur encoder revision, package versions aur field set track hote hain. Metadata change se impacted texts encode hote hain. Model version change se matching cache invalidate hota hai.

### 9. GPU benchmark mein synchronize kyun karte hain?
GPU work asynchronously queue ho sakta hai. Timer se pehle aur baad synchronize karne se execution time include hota hai.

### 10. GPU memory kam ho toh kya karoge?
Batch size half karo, unused cache release karo aur retry karo. Batch one par bhi CUDA OOM aaye toh CPU mode use karo.

### 11. Negative feedback kaise combine hota hai?
Dislikes aur skips se recency-weighted negative centroid banta hai. Us direction ka fraction positive profile se subtract hota hai. Seen video IDs eligible list se bhi hat jaate hain.

### 12. Multi-interest profile ka benefit kya hai?
Single average mein standup aur astronomy mix ho sakte hain. Alag category vectors kisi ek strong interest ko preserve kar sakte hain. Validation se check karna hota hai ki gain mila ya nahi.

### 13. Multilingual aur Hinglish equivalent hain?
Nahi. Romanized Hindi ki spelling inconsistent hoti hai. Hindi script ka strong result Hinglish performance establish nahi karta.

### 14. Relevance judgments kaise define hue?
Search se pehle har supported intent ka exact synthetic topic choose hua. Same tag wale videos relevant maane gaye. Ye proxy labels hain, human relevance survey nahi.

### 15. RRF kyun try kiya?
Ek model ke raw score ki range doosre se alag ho sakti hai. Rank-based fusion top positions reward karti hai aur absolute scale par kam depend karti hai.

### 16. Semantic MMR ka role kya hai?
Agla candidate choose karte waqt already selected items ke saath cosine overlap aur category/creator repetition check karte hain. High penalty se variety badh sakti hai aur relevance gir sakti hai.

### 17. Novelty aur semantic diversity same hain?
Novelty historical frequency se aati hai. Semantic diversity list ke pairwise cosine distance se measure hoti hai. Rare videos bhi ek jaise ho sakte hain.

### 18. Holdout freeze kyun zaroori hai?
Agar model select karne ke liye test results baar-baar dekhen toh performance overly optimistic ho sakti hai. Yahan January–March 2026 events configuration freeze ke baad generate hote hain.

### 19. Bootstrap interval kya batata hai?
Same users ke two-model differences se user pairs resample karte hain. Interval sampling uncertainty estimate karta hai. Synthetic simulator bias ya real-world deployment drift measure nahi karta.

### 20. Production mein kya monitor karoge?
Search relevance per language, cold users, p95 latency, stale embeddings, exposure distribution, user satisfaction aur negative feedback track karunga. Deployment se pehle real independent data par evaluation zaroori hai.
