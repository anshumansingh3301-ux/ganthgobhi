# Exploration aur exploitation

Exploitation mein current best estimate choose hota hai. Exploration mein uncertain options try karke feedback milta hai. Greedy smoothed reward mean maximize karta hai. Epsilon-greedy 12% random choices karta hai. UCB kam observations wale items ko uncertainty bonus deta hai. Thompson Sampling har item ke Beta(1 + successes, 1 + failures) se sample lekar largest draw choose karta hai.

40 trials mein har policy ko same latent rewards aur independent policy state milti hai. 20 items aur 10 categories se shuru karke round 201 par 10 naye items add hote hain aur preferred category change hoti hai. Total reward binary successes hai. Regret best available expected reward aur chosen expected reward ka cumulative gap hai. New items distinct newly available selections hain. Adaptation tab count hoti hai jab last 10 decisions mein 6 new preferred category mein hon. Failure ko 201 steps assign kiye hain. Coverage distinct categories ka fraction hai.

| Policy | Reward / 400 | New items | Coverage | Regret | Adapted | Mean steps incl. failures |
|---|---:|---:|---:|---:|---:|---:|
| Greedy | 202.88 | 2.45 | 86.25% | 104.35 | 57.5% | 154.13 |
| Epsilon | 194.55 | 6.8 | 100% | 112.30 | 80% | 136.85 |
| UCB | 137.40 | 10 | 100% | 171.00 | 100% | 89.33 |
| Thompson | 192.68 | 10 | 100% | 114.28 | 100% | 81.18 |

Greedy ka total reward highest tha. Thompson ne har trial mein adapt kiya aur naye items zyada cover kiye. Ye simulator ka result hai. Historical Discovery policy seeded reranking hai. Us par bandit feedback assume nahi kiya gaya. Genuine impression, position, propensity aur outcomes ke bina offline clicks se real policy uplift decide nahi kar sakte.
