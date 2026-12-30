"""The starting catalogue from the PRD, loaded once into an empty database."""

from backend.modules.categories.domain import Category, CategoryDetails
from backend.modules.categories.repository import CategoryRepository

CATALOGUE: list[tuple[str, str, list[str]]] = [
    (
        "Events, Weddings & Entertainment",
        "Photographers, decorators, DJs and more for your special day.",
        ["Photographers", "Videographers", "Event planners", "Decorators", "Makeup artists",
         "Mehendi artists", "DJs & musicians", "Anchors & hosts"],
    ),
    (
        "Home Maintenance & Repair",
        "Electricians, plumbers, carpenters and other everyday fixes.",
        ["Electricians", "Plumbers", "Carpenters", "Painters", "AC & appliance repair",
         "Pest control", "Home cleaning"],
    ),
    (
        "Medical & Healthcare",
        "Qualified nurses, caretakers and therapists who come to your home.",
        ["Home nurses", "Elderly caretakers", "Physiotherapists", "Doctor home visits",
         "Lab sample collection"],
    ),
    (
        "Education & Learning",
        "Tutors and teachers for every subject, skill and age.",
        ["Home tutors", "Online tutors", "Music teachers", "Language teachers", "Exam coaching"],
    ),
    (
        "Fitness & Wellness",
        "Trainers, yoga instructors and dieticians at your pace.",
        ["Personal trainers", "Yoga instructors", "Dieticians", "Massage therapists"],
    ),
    (
        "Food & Hospitality",
        "Home cooks, caterers and staff for meals and gatherings.",
        ["Home cooks", "Caterers", "Bartenders", "Event staff"],
    ),
    (
        "Transportation & Travel",
        "Drivers, guides and movers whenever you need them.",
        ["Drivers", "Tour guides", "Packers & movers"],
    ),
    (
        "Personal & Household Assistance",
        "Help at home with children, pets, chores and errands.",
        ["Housekeepers", "Babysitters", "Pet care", "Laundry & ironing", "Errand runners"],
    ),
]  # fmt: skip


def load_catalogue(categories: CategoryRepository) -> bool:
    """Loads the catalogue only when there are no categories yet; says whether it did.
    A setup step, not an admin's action, so it is not in the audit log."""
    if categories.top_level():
        return False
    for order, (name, description, subcategory_names) in enumerate(CATALOGUE, start=1):
        category = Category(details(name, description), sort_order=order)
        for subcategory_name in subcategory_names:
            category.add_subcategory(details(subcategory_name))
        categories.save(category)
    return True


def details(name: str, description: str = "") -> CategoryDetails:
    return CategoryDetails.create(name=name, description=description, commission_bps=None)
