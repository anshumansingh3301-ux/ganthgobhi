# GanthGobhi | Phase 2 learning guide

## Ek recommendation ko samjho

PowerShell mein project folder se `.\.venv\Scripts\python.exe main.py` chalao. Option 11 mein U0001 enter karo. U0271 ka similarity score 0.040514 hai. Option 13 se V2561 milta hai. Option 17 mein U0001, user aur V2561 enter karo. U0271 aur U0702 ne is video ke score mein positive contribution diya. Ye example poori history se hai. Evaluation sirf cutoff se pehle ka data use karta hai.

## Matrix se ranking tak

User-item matrix mein row ek user hai aur column ek video. 1,000 × 5,000 se 50 lakh possible pairs bante hain. Sirf 50,000 pairs observed hain. Baaki 99% missing hain. Sparse CSR representation observed values aur unke column positions store karti hai.

| Signal | Initial weight | Validation se selected KNN |
|---|---:|---:|
| Like | +3 | +2 |
| Share | +4 | +3 |
| Completion | 0 se +3 | 0 se +5 |
| Skip | −2 | −1 |
| Dislike | −5 | −4 |

80% watch aur like ka initial score 0.8 × 3 + 3 = 5.4 hai. Skip normal score ko replace karta hai aur dislike sabse pehle maana jaata hai. Exact duplicate events preprocessing mein hat jaate hain. Alag time par repeat views ka mean lete hain. Agar mean zero ho tab bhi seen matrix us video ko dobara recommend hone se rokta hai.

**User KNN** mein similar users ke liked ya achhe watch signals wale videos candidates bante hain. **Item KNN** mein pehle dekhe videos se similar videos tak jaate hain. Dono mein cosine do positive vectors ki direction compare karta hai. Common positive entries ki count n ho toh similarity ko n/(n+5) se multiply karte hain. Ek common entry par multiplier 1/6 hai. Negative entries similarity nahi banati, lekin final weighted sum mein score ghata sakti hain.

**Implicit ALS** har user aur video ko numbers ka chhota vector deta hai. In numbers ko latent factors kehte hain. Har round mein ek side fixed rakhkar doosri side solve karte hain. Dono vectors ka dot product predicted preference hai. Positive target 1 aur negative ya missing target 0 hai. Missing confidence 1 aur observed confidence 1 + 2 × absolute score hai. Dislike zero target ko zyada strongly enforce karta hai. Factor 61 ko comedy jaisa human label automatically nahi de sakte.

**Cold start** mein NEW enter karo. Positive prediction available na ho toh engagement-based popularity use hoti hai. Unknown spelling par error aata hai. Unseen videos jinke interactions nahi hain unke liye future hybrid mein content features kaam aa sakte hain.

## Experiment ka result kaise padhein

January–June se train karke July–September par settings compare ki. Phir January–September se dobara train karke October–December par final score measure kiya. TF-IDF ka P@5 4.84% aur item KNN ka P@10 3.15% tha. Pehle paanch slots aur poori list ke goals alag ho sakte hain. Coverage poore catalogue ki reach hai. Diversity ek list ke andar alag categories ke pairs ka fraction hai.

## 15 interview questions aur answers

### 1. Collaborative filtering aur content filtering mein kya difference hai?
Content model title, tags aur description compare karta hai. Collaborative filtering common behaviour se relation seekhti hai, isliye different words wale videos bhi paas aa sakte hain. Naye video ke paas text ho sakta hai jabki co-watch data abhi nahi hota.

### 2. Watch time ko normalize kyun karein?
60 seconds ka watch ek minute ke clip ke liye 100% aur das minute ke video ke liye 10% hai. Completion fraction length ka difference account karta hai. KNN voting mein row L2 normalization bhi use hota hai taaki bahut active users ka influence control ho.

### 3. Missing pair aur dislike alag kaise hain?
Missing ka matlab exposure unknown hai. Dislike direct negative evidence hai. Seen mask exclusion decide karta hai aur signed score preference. ALS mein dono zero target lete hain lekin dislike par higher penalty hai.

### 4. Sparse matrix ka benefit kya hai?
Dense matrix har missing pair ke liye bhi storage leti hai. CSR values, column indices aur row pointers store karti hai. Is project mein similarity ko 256-row blocks mein compute karke sirf top K edges rakhte hain. Full pairwise matrix store nahi hoti.

### 5. Cosine similarity ka formula kya hai?
Dot product ko dono vector lengths ke product se divide karte hain. Normalized vectors par sirf dot product chahiye. Zero vector ke paas usable direction nahi hoti, isliye empty history par neighbors force nahi karte.

### 6. Minimum overlap aur shrinkage kab useful hain?
Ek shared video accidental match ho sakta hai. Minimum overlap hard filter hai, shrinkage soft discount hai. Yahan minimum 2 lagane se bahut links gayab hue. Validation ne 1 aur shrinkage constant 5 wali settings select ki.

### 7. K ko kaise choose karoge?
Chhota K strong matches tak limited hota hai aur noisy history se sensitive ho sakta hai. Bada K zyada candidates deta hai lekin weak signals bhi la sakta hai. 10, 20 aur 50 ko same validation period par compare kiya. Dono KNN ke liye 50 select hua.

### 8. User KNN score ko explain kaise karoge?
Har neighbor ki shrunk cosine similarity ko uske normalized candidate feedback se multiply karo. Sab contributions jodo. V2561 mein U0271 ka +0.01250 aur U0702 ka +0.00421 contribution tha. Ye score model ke andar ranking ke liye hai.

### 9. Item KNN mein co-watch ka kya role hai?
Video columns ko common positive viewers connect karte hain. Har watched seed se candidate tak edge ka weight seed feedback se multiply hota hai. V2504 ke liye V2958 strongest positive source tha. Top K pruning ke baad reverse edge rehna guaranteed nahi hai.

### 10. Implicit ALS explicit ratings se kaise alag hai?
Explicit ratings mein stars directly predict kar sakte hain. Implicit ALS preference aur evidence strength alag rakhta hai. Missing pairs ko low confidence se include karta hai aur strong events fitting mein zyada influence dete hain.

### 11. Latent dimension aur regularization ka effect kya hai?
Factors badhane se model complex patterns represent kar sakta hai, saath mein compute aur overfitting risk badhta hai. L2 regularization large vectors ko penalize karti hai. Yahan 16, 32, 64 factors aur 0.1, 1.0 regularization test ki. 64 aur 1.0 validation winner the.

### 12. Temporal leakage kaise prevent karoge?
Features, popularity aur neighbors sirf prediction date se pehle ke events se fit karo. Future uploads candidate pool mein mat lo. Validation aur final test alag rakho. Tests verify karte hain ki future rows validation ko affect nahi karti hain.

### 13. Precision, recall, NDCG aur hit rate kya batate hain?
10 mein 2 relevant aur total 5 relevant hon toh P@10 20% aur R@10 40% hai. Hit rate user ko kam se kam ek hit mila ya nahi dekhta hai. NDCG top positions par relevant hits ko zyada reward karta hai. Ye example measured result se alag hai.

### 14. Popularity diverse hokar bhi low coverage kaise de sakti hai?
Har user ko same ten videos mil sakte hain jo alag categories se hain. List ke andar diversity high hogi lekin 5,000 videos mein reach sirf 10 hogi. Isliye relevance, coverage aur diversity saath dekhte hain.

### 15. Phase 3 mein models kaise combine karoge?
Pehle content aur collaborative candidates ka union lekar watched items hata sakte hain. Scores ke scales alag hain, isliye validation par calibration ya rank fusion compare karna hoga. Sparse users ke liye content ko zyada importance mil sakti hai. Final comparison ke liye fresh untouched period chahiye. Hybrid abhi implement nahi hua hai.
