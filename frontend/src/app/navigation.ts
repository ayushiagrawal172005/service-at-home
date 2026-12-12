import {
  BadgeCheck,
  Briefcase,
  CalendarCheck,
  CalendarClock,
  ClipboardList,
  KeyRound,
  LayoutGrid,
  MapPin,
  ShieldCheck,
  UserRound,
  type LucideIcon,
} from "lucide-react";

export interface NavPage {
  to: string;
  label: string;
  Icon: LucideIcon;
}

/** The pages of each area, shown in its side menu. */
export const ACCOUNT_PAGES: NavPage[] = [
  { to: "/account/profile", label: "Profile", Icon: UserRound },
  { to: "/account/addresses", label: "Saved addresses", Icon: MapPin },
  { to: "/account/security", label: "Account security", Icon: KeyRound },
];

export const PROVIDER_PAGES: NavPage[] = [
  {
    to: "/provider/profile",
    label: "Profile & verification",
    Icon: BadgeCheck,
  },
  { to: "/provider/bookings", label: "Bookings", Icon: CalendarCheck },
  { to: "/provider/listings", label: "Your services", Icon: ClipboardList },
  { to: "/provider/availability", label: "Working hours", Icon: CalendarClock },
];

export const ADMIN_PAGES: NavPage[] = [
  { to: "/admin/providers", label: "Provider verification", Icon: BadgeCheck },
  { to: "/admin/categories", label: "Service categories", Icon: LayoutGrid },
];

/** Links in the header's account menu to the other areas. */
export const MY_BOOKINGS: NavPage = {
  to: "/bookings",
  label: "My bookings",
  Icon: CalendarCheck,
};

export const PROVIDER_AREA: NavPage = {
  to: "/provider",
  label: "Provider area",
  Icon: Briefcase,
};

export const ADMIN_AREA: NavPage = {
  to: "/admin",
  label: "Admin console",
  Icon: ShieldCheck,
};
