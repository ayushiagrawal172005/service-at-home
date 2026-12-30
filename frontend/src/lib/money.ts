/** ₹1,23,456 or ₹499.50, written the Indian way. The server sends whole paise. */
export function formatRupees(paise: number): string {
  return new Intl.NumberFormat("en-IN", {
    style: "currency",
    currency: "INR",
    minimumFractionDigits: paise % 100 === 0 ? 0 : 2,
  }).format(paise / 100);
}

/** What a user types in rupees, as the whole paise the server expects. */
export function toPaise(rupees: string): number {
  return Math.round(Number(rupees) * 100);
}
