$ErrorActionPreference="Stop"
$info=Get-Content -LiteralPath "$PSScriptRoot\.local\backend\running.json" -Raw | ConvertFrom-Json
$base="http://127.0.0.1:$([int]$info.port)/api/v1"
$headers=@{}
function Invoke-RecMindApi($verb,$path,$payload){
    $a=@{Uri="$base/$path";Method=$verb;Headers=$headers;TimeoutSec=120}
    if($null -ne $payload){$a.Body=$payload|ConvertTo-Json -Compress;$a.ContentType="application/json"}
    Invoke-RestMethod @a
}
$bytes=New-Object byte[] 32
$rng=[Security.Cryptography.RandomNumberGenerator]::Create()
$rng.GetBytes($bytes)
$rng.Dispose()
$login=@{email="trial-$([guid]::NewGuid().ToString('N'))@example.com";password=[Convert]::ToBase64String($bytes)}
$user=Invoke-RecMindApi POST auth/register ($login+@{name="Temporary trial"})
try{
    $pair=Invoke-RecMindApi POST auth/login $login
    $headers.Authorization="Bearer $($pair.access_token)"
    $first=Invoke-RecMindApi GET recommendations/feed
    $id=$first.items[0].video_id
    $null=Invoke-RecMindApi POST interactions/watch @{video_id=$id;seconds=1}
    $null=Invoke-RecMindApi POST interactions/like @{video_id=$id}
    $next=Invoke-RecMindApi GET recommendations/feed
    $example=Invoke-RecMindApi GET "recommendations/$($next.items[0].video_id)/explain"
    $null=Invoke-RecMindApi POST auth/logout
    $example | ConvertTo-Json -Depth 5
}finally{
    $headers=@{}
    $pair=Invoke-RecMindApi POST auth/login $login
    $headers.Authorization="Bearer $($pair.access_token)"
    $null=Invoke-RecMindApi DELETE users/me @{password=$login.password;confirmation="DELETE $($user.id)"}
}

