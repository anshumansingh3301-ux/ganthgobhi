# GanthGobhi demonstration and interview scripts

This is an AI-assisted engineering portfolio. Describe only the work you reviewed and can explain. Timings include live interaction. Rehearse on a warmed local instance with synthetic data. Close private tabs and hide the location bar before recording. Never show a personal database.

## 30 seconds • English

GanthGobhi is an AI-assisted local project that connects a recommendation simulator with creator analytics. Its hybrid feed combines text, collaborative and session signals. I can change the weights, explain a ranked item and inspect the trade-off between ranking quality and catalogue coverage. A separate Creator Studio turns authorized reports into experiments. The evaluation is synthetic, so I would validate it with real exposure data before any deployment.

## 30 seconds • Hinglish

GanthGobhi ek AI-assisted project hai jisme viewer ko feed ka logic samajh aata hai aur creator apna data analyze kar sakta hai. Playground mein weights change karke ranking compare hoti hai. Studio mein retention aur topic performance dekh kar next experiment plan karte hain. Results synthetic data par hain. Real platform performance abhi verify karni hogi.

## Two minutes • English

Start at the landing page. GanthGobhi asks two related questions. Why might a viewer see a particular item, and how could a creator choose a better experiment? The project keeps those questions in separate data workflows. This demo contains synthetic catalogue records. Its creator history does not train the feed.

Open the playground. Content retrieval uses TF-IDF and sentence embeddings. Collaborative retrieval uses neighbour methods and implicit matrix factorization. Their outputs can be blended or fused by rank. The project also evaluates a LightGBM model on candidates grouped by user. Recent feedback is interpreted alongside longer-term preferences. A new viewer can select interests, although that does not solve every cold-start case.

Open the evaluation chart. The most interesting result is a trade-off. Across 400 synthetic histories, the learned model achieved about 0.083 NDCG at ten. The optimized baseline was about 0.079. The paired uncertainty interval includes zero, and the learned policy covered fewer catalogue items. That evidence supported keeping the existing default.

Open Studio. Here a creator maps a local export, separates totals, and checks what the denominator represents. With timestamp data they can annotate retention changes and draft a hook experiment. A single average cannot produce a retention curve. The app uses React, TypeScript, FastAPI and SQLAlchemy with SQLite or PostgreSQL. This is AI-assisted project work. It runs locally and still needs live provider authorization, hosted security review and realistic traffic testing.

## Two minutes • Hinglish

Pehla sawaal hai ki viewer ko ye video kyun mila. Doosra hai ki creator agla experiment kaise choose kare. GanthGobhi dono explain karta hai, lekin dono datasets alag hain. Demo mein generated catalogue aur synthetic creator channels hain.

Playground kholkar content weight change karein. Content similarity titles aur descriptions se aati hai. Collaborative methods similar users aur co-watched items se candidates nikaalte hain. ALS hidden preference vectors seekhta hai. Recent session ke actions aur purani history ko saath dekha jata hai. LightGBM bhi evaluate hua hai.

Ab chart dikhayein. 400 synthetic users ke holdout mein learned model ka NDCG@10 roughly 0.083 tha aur optimized baseline ka 0.079. Difference ka interval zero include karta hai. Coverage bhi kam thi. Isliye ek metric dekh kar default change nahi kiya.

Creator Studio mein authorized export ke columns map hote hain. Total aur video rows ko alag store karte hain. Agar timestamp data mila to retention drop inspect kar sakte hain. Cause assume karne ke bajay hook experiment plan karte hain. Backend FastAPI hai aur UI React TypeScript par hai. Local SQLite aur temporary PostgreSQL tests hue hain. Project AI assistance ke saath bana hai. Real provider access, hosted security aur production load abhi verify karne honge.

## Five-minute technical walkthrough

**0:00–0:45** Show the architecture diagram. Trace browser authentication to FastAPI, the session record and the owner filter. Explain the distinction between the temporary trial and the dedicated Lite store. Hinglish cue — login ke baad har request par user aur resource ka ownership verify hota hai.

**0:45–1:45** Show the pipeline. Describe lexical overlap, semantic vectors, KNN and ALS. Point out that a candidate missing from the pool cannot be rescued by LambdaMART. Compare retrieval recall with Recall@10. Move a weight and inspect changes. Cue — shortlist aur final order ka kaam alag hai.

**1:45–2:40** Use the evaluation table. Explain grouped queries, earlier snapshots, positive-label policy and disjoint validation and test user slices. Explain why the paired difference and coverage informed the release decision. Cue — score thoda badha, uncertainty aur concentration bhi dekhni hai.

**2:40–3:35** Show the ER diagram. Trace a daily observation back to an import batch. Explain overlap checks, the missing-value policy, transactions and the distinction between summed and unique reach. Demonstrate a rollback only on a disposable practice import. Cue — ek hi date ka data do baar add nahi hota.

**3:35–4:25** Show the creator chart, one retention annotation and a test hypothesis. Explain why a higher historical CTR is observational. Show Wilson intervals only with independent binary outcomes. Cue — result ek clue hai, cause prove nahi hua.

**4:25–5:00** Show local timing and test evidence. Discuss model startup, cache lifetime, the lighter overview response and the limits of a single worker. Close with pending OAuth and deployment work. Cue — local verification complete hone se public readiness automatic nahi hoti.

## Ten-minute screen demo and voice-over

| Time | Screen action | English narration and Hinglish cue |
|---|---|---|
| 0:00–0:40 | Start on the landing page. Show the temporary session label. | “This is a local, AI-assisted engineering project. All channels on screen are synthetic.” Demo data clear rakhein. |
| 0:40–1:25 | Move the two-signal slider from 30 to 80. Open the full playground. | “The preview illustrates weighting. The live lab compares six input signals.” Preview aur live retrieval alag dikhayein. |
| 1:25–2:20 | Select an item and open its explanation. | “A contribution explains this model’s score. It cannot explain a third-party platform.” Ranking reason ka scope batayein. |
| 2:20–3:05 | Search for a gaming topic and compare keyword and semantic results on the full installation. | “Text overlap and semantic similarity can retrieve different items.” Lite mein character hashing bolna zaroori hai. |
| 3:05–3:45 | Play the sample clip. Return to the simulator. | “This generated clip demonstrates playback. The catalogue is metadata.” Personal videos mat dikhayein. |
| 3:45–4:40 | Open the model chart. Compare learned and optimized rows. | “The interval includes zero, and the learned model reaches fewer distinct items.” Winner assume nahi karte. |
| 4:40–5:35 | Open Creator Studio, load demo channels if needed, switch between Gaming and Reels. | “Reach can repeat across posts. It needs a different interpretation from views.” Platform metrics ko mix nahi karte. |
| 5:35–6:20 | Show the packaged synthetic preview screenshot or use a new practice profile in private mode. | “Here is the column mapping step. Daily observations support date filters. Totals stay separate.” Screenshot ko live import mat bolna. |
| 6:20–7:05 | Open Retention, read two actual points, add a note. | “We can flag a change in the curve. We cannot infer its cause from this chart.” Timestamp data zaroori hai. |
| 7:05–7:55 | Run topic clustering. Inspect sample size and comparable titles. | “The idea is grounded in this channel’s history. It makes no claim about global trends.” Evidence aur limitation padhein. |
| 7:55–8:45 | Add an observational experiment and compare a hypothetical CTR scenario. | “This is arithmetic using stated assumptions. Randomized assignment would require another study.” Guarantee nahi hai. |
| 8:45–9:25 | Save an idea, change its stage and open a synthetic PDF report. | “The planner records intent. No content is published.” Calendar aur report dikhayein. |
| 9:25–10:00 | Open the release evidence, reset the temporary demo. | “The next gates are real provider access, physical device checks and deployment review.” Testing scope aur pending items clear rakhein. |
