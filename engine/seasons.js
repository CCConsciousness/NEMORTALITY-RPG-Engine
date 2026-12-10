const seasons=[
{name:'spring',grass:['#718e4c','#668347','#829b57','#58753d'],flowers:1},
{name:'summer',grass:['#77934a','#68803e','#93a65b','#5d7538'],flowers:1},
{name:'autumn',grass:['#8d864d','#77743d','#a39a59','#696238'],flowers:.5},
{name:'winter',grass:['#c0c9c6','#a9b6b4','#d7ded8','#909f9c'],flowers:0}
];
export function seasonAt(minute){const day=Math.floor(Math.max(0,minute)/1440);return seasons[Math.floor(day/30)%4];}
export function gardenCount(minute){const day=Math.floor(Math.max(0,minute)/1440);return Math.floor(Math.min(12,2+Math.floor(day/3))*seasonAt(minute).flowers);}
