import {
  Car,
  ChefHat,
  Dumbbell,
  GraduationCap,
  HandHeart,
  PartyPopper,
  Sparkles,
  Stethoscope,
  Wrench,
  type LucideIcon,
} from "lucide-react";

interface CategoryLook {
  Icon: LucideIcon;
  tint: string;
}

const LOOKS: Record<string, CategoryLook> = {
  "events-weddings-entertainment": {
    Icon: PartyPopper,
    tint: "bg-pink-50 text-pink-600",
  },
  "home-maintenance-repair": {
    Icon: Wrench,
    tint: "bg-amber-50 text-amber-600",
  },
  "medical-healthcare": { Icon: Stethoscope, tint: "bg-rose-50 text-rose-600" },
  "education-learning": {
    Icon: GraduationCap,
    tint: "bg-indigo-50 text-indigo-600",
  },
  "fitness-wellness": {
    Icon: Dumbbell,
    tint: "bg-emerald-50 text-emerald-600",
  },
  "food-hospitality": { Icon: ChefHat, tint: "bg-orange-50 text-orange-600" },
  "transportation-travel": { Icon: Car, tint: "bg-sky-50 text-sky-600" },
  "personal-household-assistance": {
    Icon: HandHeart,
    tint: "bg-violet-50 text-violet-600",
  },
};

const NEW_CATEGORY_LOOK: CategoryLook = {
  Icon: Sparkles,
  tint: "bg-brand-50 text-brand-600",
};

/** A category's icon and colours; categories added later share one look. */
export function categoryLook(slug: string): CategoryLook {
  return LOOKS[slug] ?? NEW_CATEGORY_LOOK;
}
