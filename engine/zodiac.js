// Traditional symbolic associations, not scientific personality predictions.
export const western=[
['♈','Aries','Mar 21 – Apr 19','Fire','Cardinal','Mars','Initiative and courage','Immediate emotional responses; independence','Mercury','Transform impulsiveness into purposeful thought.'],
['♉','Taurus','Apr 20 – May 20','Earth','Fixed','Venus','Stability and values','Comfort, security and sensory grounding','Vulcan','Transform attachment into inner strength.'],
['♊','Gemini','May 21 – Jun 20','Air','Mutable','Mercury','Curiosity and communication','Processes feelings through conversation','Venus','Reconcile opposites through understanding.'],
['♋','Cancer','Jun 21 – Jul 22','Water','Cardinal','Moon','Care and belonging','Emotional safety and nurturing','Neptune','Expand personal care into universal compassion.'],
['♌','Leo','Jul 23 – Aug 22','Fire','Fixed','Sun','Creativity and self-expression','Warmth, recognition and loyalty','Sun','Transform self-expression into generous service.'],
['♍','Virgo','Aug 23 – Sep 22','Earth','Mutable','Mercury','Discernment and practical service','Order, usefulness and reflection','Moon','Nurture inner growth through patient service.'],
['♎','Libra','Sep 23 – Oct 22','Air','Cardinal','Venus','Balance and relationships','Harmony and reciprocal connection','Uranus','Seek balance through conscious choice.'],
['♏','Scorpio','Oct 23 – Nov 21','Water','Fixed','Mars / Pluto','Depth and transformation','Privacy, intensity and trust','Mars','Meet inner conflict with courage and self-mastery.'],
['♐','Sagittarius','Nov 22 – Dec 21','Fire','Mutable','Jupiter','Exploration and meaning','Freedom, optimism and perspective','Earth','Direct aspiration toward grounded purpose.'],
['♑','Capricorn','Dec 22 – Jan 19','Earth','Cardinal','Saturn','Responsibility and perseverance','Structure and emotional restraint','Saturn','Transform ambition into disciplined service.'],
['♒','Aquarius','Jan 20 – Feb 18','Air','Fixed','Saturn / Uranus','Innovation and community','Autonomy and shared ideals','Jupiter','Cultivate wisdom through service to humanity.'],
['♓','Pisces','Feb 19 – Mar 20','Water','Mutable','Jupiter / Neptune','Imagination and compassion','Sensitivity and emotional connection','Pluto','Release limiting attachments and cultivate compassion.']
];
export const chinese=[
['🐀','Rat',2020,'Yang','Water','Resourcefulness and adaptability'],
['🐂','Ox',2021,'Yin','Earth','Patience and perseverance'],
['🐅','Tiger',2022,'Yang','Wood','Courage and independence'],
['🐇','Rabbit',2023,'Yin','Wood','Gentleness and diplomacy'],
['🐉','Dragon',2024,'Yang','Earth','Vitality and aspiration'],
['🐍','Snake',2025,'Yin','Fire','Reflection and discernment'],
['🐎','Horse',2026,'Yang','Fire','Freedom and enthusiasm'],
['🐐','Goat',2027,'Yin','Earth','Creativity and cooperation'],
['🐒','Monkey',2028,'Yang','Metal','Ingenuity and curiosity'],
['🐓','Rooster',2029,'Yin','Metal','Precision and diligence'],
['🐕','Dog',2030,'Yang','Earth','Loyalty and fairness'],
['🐖','Pig',2031,'Yin','Water','Generosity and sincerity']
];
export function zodiacEntry(tradition,index){
 const entries=tradition==='chinese'?chinese:western;
 return entries[((index%12)+12)%12];
}
