import { KeyRound, MapPin, UserRound } from "lucide-react";

/** The account area's pages, shown in its side menu and the header menu. */
export const ACCOUNT_PAGES = [
  { to: "/account/profile", label: "Profile", Icon: UserRound },
  { to: "/account/addresses", label: "Saved addresses", Icon: MapPin },
  { to: "/account/security", label: "Account security", Icon: KeyRound },
];
