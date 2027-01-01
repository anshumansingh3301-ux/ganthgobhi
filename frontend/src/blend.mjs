export function blend(content,collaborative,percent){
 if(!Number.isFinite(percent)||percent<0||percent>100)throw new RangeError("Invalid percentage")
 return (content*percent+collaborative*(100-percent))/100
}
