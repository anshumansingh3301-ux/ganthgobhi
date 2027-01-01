# Future client contract

Frontend code abhi create nahi hua hai. Browser app ke liye base URL http://127.0.0.1:8000/api/v1 rahega. Different port ho to launcher ka printed URL use karein. Allowed origins RECMIND_ORIGINS JSON list se configure hote hain. Credentials cookies off hain.

1. Register aur login ke JSON contracts Swagger mein dekhein. Access token memory mein rakhein. 401 par exactly one refresh request coordinate karein. New pair atomically replace karein. Failure par sign-in maangein.
2. GET /recommendations/feed?limit=5 par response ke items render kar sakte hain. playable false ka meaning metadata-only hai. Score ko percent mein convert na karein. Duplicate rendering avoid karne ke liye video_id ko key banayein.
3. Next page ke liye same model aur returned next_cursor ko cursor parameter mein bhejein. Null par stop karein. 409 par list reset karein. Feedback successful ho to old cursor discard karein.
4. Actual display hone par impression event position ke saath send karein. Watch seconds cumulative per viewing session hain. Retries mein same event_id rakhein. Batch limit 100 hai. Session end mein current session_id pass karein.
5. ws://127.0.0.1:8000/api/v1/ws par connect karke five seconds ke andar JSON object with access_token bhejein. URL mein token na rakhein. connected, recommendations, profile, interests, session aur authorized training notifications types array mein aati hain. Snapshot change hone par relevant REST resource refetch karein. 4401 par refresh karke reconnect karein. 4403 par origin verify karein. Disconnect par exponential backoff with jitter rakhein. Reconnection par current state dobara read karein. Event replay guaranteed nahi hai.
6. Socket unavailable ho to /sessions/current, /users/me/interests, /recommendations/feed aur admin ke liye /admin/model-status poll kar sakte hain. Errors mein request_id support debugging ke liye hai. Logs mein raw tokens ya search queries na bhejein.
