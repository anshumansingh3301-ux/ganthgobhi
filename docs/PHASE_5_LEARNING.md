# GanthGobhi | Phase 5 in Hinglish

## Pehla experiment

Terminal mein 31 choose karke Gaming preference select karo. Generated local ID save rakho. 32 se nayi session start karo. 40 se feed dekho. 33 mein V0501 enter karo. Agar simulation mein video complete dekhna hai toh completion aur screen par dikhayi gayi duration enter karo. 34 se like karo. 36 mein profile aur 41 mein list comparison dekho. Option 43 alag database mein ready-made experiment chalata hai.

**Event-driven architecture** mein action aate hi system ek record banata hai. Impression ka matlab item dikhaya gaya. Click ka matlab user ne item select kiya. Dono ko separate rakhna CTR ke liye zaroori hai.

**Feature engineering** raw actions se useful numbers nikalti hai. 120 seconds ke video ko 90 seconds dekhna 75% hai. Seek se playhead badh sakta hai lekin watched seconds nahi. Isliye actual cumulative counter use hota hai.

**Memory** teen scopes mein hai. Current session aaj ki immediate need dikhata hai. Short memory recent pattern aur long memory established taste ko represent karti hai. Half-life 2 din ho toh 4 din baad raw signal ka 25% weight bachega. Normalization ke baad final profile mein uska share baaki signals par bhi depend karega.

**Feedback loop** tab ban sakta hai jab system gaming zyada dikhata hai aur naturally gaming par zyada actions milte hain. Exploitation strongest signals follow karta hai. Exploration controlled amount mein naye topics try karta hai. Is experiment mein variety badhi, lekin hits kam hue.

**SQLite** ek local database file hai. SQLAlchemy Python objects aur SQL queries ko organize karta hai. Transaction poora batch commit karti hai ya error par rollback karti hai. User feedback local hai. Neural encoder, global KNN graph aur item factors har click par train nahi hote.

## 20 technical interview questions

### 1. Event ID kyun zaroori hai?
Network ya UI retry se same action do baar aa sakta hai. Unique ID existing payload se match kare toh second delivery ignore hoti hai. Same ID par different payload conflict hai.

### 2. Session ka purpose kya hai?
Session related actions ko group karti hai. Long-term gaming fan ek session mein coding explore kar sakta hai. Same user ki multiple sessions se temporary aur persistent interests alag dikhte hain.

### 3. Out-of-order event kaise handle hota hai?
Event time aur insertion sequence se order decide karte hain. Late like agar unlike se pehle hua tha toh final state unlike hogi, chahe like baad mein deliver hua ho.

### 4. CTR ka denominator kya hai?
Shown impressions denominator hain. Ek prior impression ko ek click se match karte hain. Bina matching impression ke click raw counter mein rehta hai aur CTR artificially increase nahi karta.

### 5. Watch time kaise protect hota hai?
Ek session aur video ke counters 10, 10, 15 aayen toh total 15 hai. Pause ke dauran progress ignore hota hai. Replay separate flag hai, isliye repeat watching ka exact total conservative hai.

### 6. Missing aur negative feedback alag kyun?
User ne item dekha hi na ho sakta hai. Missing signal neutral hai. Dislike explicit negative hai aur item future feed se exclude hota hai.

### 7. Time decay ka formula kya hai?
Weight ko 2 raised to negative age divided by half-life se multiply karte hain. Chhoti half-life signals ko jaldi fade karti hai aur temporal drift capture karne mein help karti hai.

### 8. Multiple memories kaise combine karoge?
Har scope ke category scores ko absolute total se normalize karte hain. Configured shares se weighted sum nikalte hain. Empty windows ka contribution zero hota hai aur final renormalization remaining evidence ko balance karti hai.

### 9. Interest shift kaise confirm hota hai?
Single accidental click sufficient nahi hai. Kam se kam do alag positive items, minimum session affinity aur long-term interest se meaningful difference chahiye. Feed alert se pehle react kar sakti hai.

### 10. Cache invalidation kya hai?
New event se purani cached history stale ho sakti hai. Commit ke baad affected user ka cache evict hota hai. Read par record count aur sequence bhi compare hote hain.

### 11. Online inference aur online training mein difference kya hai?
Online inference updated profile se abhi prediction banata hai. Online training learned parameters ko update karti hai. Yahan ALS ka ek user vector solve hota hai aur shared item factors fixed rehte hain.

### 12. Catalogue retraining offline kyun?
Global neighbour graphs aur factors fit karne ka compute cost ek event update se zyada hai. Alag command se rebuild karna easier to test hai. Private session history automatic training input nahi hai.

### 13. KNN mein new user kaise score hota hai?
Local interactions se sparse vector banate hain. Positive overlap se existing users ke nearest neighbours milte hain aur unke feedback se votes aate hain. Overlap na mile toh content aur popularity usable hain.

### 14. SQLite se PostgreSQL migrate kaise karoge?
Portable SQLAlchemy tables maintain karo. Server connection, migrations aur permissions configure karo. FK cascades, JSON data types, concurrent writes aur generated IDs ko staging copy par verify karo.

### 15. Transaction rollback kab useful hai?
Agar ten feed impressions ke batch mein ek unknown video ID ho, partial list store karna analytics distort karega. Rollback ranking aur related events ko consistent rakhta hai.

### 16. Repetition saturation kaise reduce karoge?
Same positive action ko repeatedly count mat karo. Category scores bound karo. Reranking mein same creator, topic aur category ke liye increasing penalty use karo. Alternatives available nahi hain toh limits relax hoti hain.

### 17. Chronological replay mein leakage kaise avoid hota hai?
Pehle prediction nikalte hain aur uske baad actual event observe karte hain. Target video aur watch feedback ko current profile se pehle add karna unfair advantage deta hai.

### 18. Recall aur hit rate equal kyun aaye?
Next-positive evaluation mein har eligible step ka sirf ek target hai. Top ten mein mila toh dono one hain. Whole-period cold experiment mein multiple positives hote hain, isliye values alag ho sakti hain.

### 19. Paired confidence interval ka benefit kya hai?
Same user ki predictions independent nahi hoti hain. User clusters resample karne se uski saari observations saath rehti hain. Zero cross karne wala difference clear performance gain establish nahi karta.

### 20. MovieLens ko video events mein convert kyun nahi kiya?
Rating ek explicit opinion hai. Usse watch duration, skip, share ya impression recover nahi hote. Isliye adapter MAE aur RMSE measure karta hai aur video replay ka result separately report hota hai.
