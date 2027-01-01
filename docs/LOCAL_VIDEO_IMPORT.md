# Private local video library

Import dialog mein apni authorized MP4 ya WebM file select karein. Maximum 256 MiB per video hai. Title aur category required hain. Tags aur description optional hain. FFmpeg aur FFprobe PATH par hone chahiye. H.264 MP4 ya VP9 WebM try karein. Actual support browser aur codecs par depend karta hai. Unsupported, damaged ya very short clips reject ho sakte hain.

## Import flow

Frontend raw binary request POST /api/v1/media/import par bhejta hai. Content-Type aur URL-encoded X-Video-Info metadata validate hote hain. Server generated random ID se private file save hoti hai. Original folder path client se accept nahi hota. MIME, container signature, codec, dimensions, duration aur maximum size check hote hain. FFprobe metadata read karta hai aur FFmpeg video ke actual frame se JPEG poster banata hai. Untrusted public uploads ke liye hardened transcoding sandbox available nahi hai.

Default location .local/backend/media hai. Source code aur distributable archive se alag hai. Media database rows user-owned hain. Scoped HttpOnly cookie se file aur poster endpoint account verify karta hai. Range requests se seeking possible hai. Private file ko public link mein convert nahi kiya jaata. Delete confirmation ke baad metadata aur events cascade delete hote hain. File removal commit ke baad hoti hai. Windows mein file lock ho to server log locally check karein.

## Playback aur retrieval

Player native controls mein seek, volume aur fullscreen hain. Speed selector available hai. Video focus hone par K ya space play/pause, J/L five-second seek, M mute aur F fullscreen hai. Shorts mein Up/Down ya swipe use karein. Browser autoplay block kare to Play click karein. Autoplay next option Settings mein bhi hai.

Client play, pause, seek, periodic progress aur ended events bhejta hai. Measured seconds positive media movement aur elapsed time se estimate hote hain. Seek jump ko watch time nahi add kiya jaata. Abrupt tab close ya connection loss par last unsent interval miss ho sakta hai. Playback analytics client-reported hain. Synthetic watches Phase 5 ledger ke through API simulator events mein record hote hain. Local playback_events table separate hai.

Search mein Local choose karein. Content search character TF-IDF aur Semantic search multilingual text embeddings se title, category, description aur tags rank karte hain. Retrieval sirf current account ke visible videos par apply hoti hai. Frames aur audio ka AI analysis nahi hota. Local library collaborative training aur synthetic model evaluation se separate hai.

Test evidence mein FFmpeg-generated original colour pattern use hua. Uploaded test video archive mein include nahi hua. Browser screenshot player.png authentic playback dikhata hai.
