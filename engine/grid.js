export function canMove(map,x,y){return Number.isInteger(x)&&Number.isInteger(y)&&y>=0&&y<map.length&&x>=0&&x<map[y].length&&map[y][x]===0;}
export function move(map,position,dx,dy){if(Math.abs(dx)+Math.abs(dy)!==1)return position;const x=position.x+dx,y=position.y+dy;return canMove(map,x,y)?{x,y}:position;}
