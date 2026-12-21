// Small counts read better as words inside a sentence, which is how the
// design writes them ("Nine pathways, one portal.", "five ways in"). The
// numbers themselves come from real data, so these have to be spelled at
// render time rather than written into the copy — otherwise the sentence goes
// stale the moment a pathway or an audience is added.
//
// Spelled through ninety-nine so a catalog past twelve stays a word
// ("Sixteen pathways, one portal.") instead of falling back to a digit.
const ONES = [
  "zero",
  "one",
  "two",
  "three",
  "four",
  "five",
  "six",
  "seven",
  "eight",
  "nine",
  "ten",
  "eleven",
  "twelve",
  "thirteen",
  "fourteen",
  "fifteen",
  "sixteen",
  "seventeen",
  "eighteen",
  "nineteen",
];

const TENS = [
  "",
  "",
  "twenty",
  "thirty",
  "forty",
  "fifty",
  "sixty",
  "seventy",
  "eighty",
  "ninety",
];

export function spellNumber(count) {
  if (!Number.isInteger(count) || count < 0 || count > 99) {
    return String(count);
  }
  if (count < 20) return ONES[count];
  const tens = TENS[Math.floor(count / 10)];
  const ones = count % 10;
  return ones ? `${tens}-${ONES[ones]}` : tens;
}

// Same word with its first letter capitalised, for the start of a sentence.
export function spellNumberCapitalised(count) {
  const word = spellNumber(count);
  return word.charAt(0).toUpperCase() + word.slice(1);
}
