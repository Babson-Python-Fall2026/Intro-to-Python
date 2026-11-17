"""The four application-specific actions called by the menu wrapper."""

from math import pi


def get_positive_number(prompt):
    """Ask for a positive number. Enter without typing cancels."""
    while True:
        raw = input(f"{prompt} (Enter to cancel): ").strip()
        if raw == "":
            return None
        try:
            number = float(raw)
            if 0 < number < float("inf"):
                return number
        except ValueError:
            pass
        print("Please enter a positive number.")


def rectangle_area():
    length = get_positive_number("Length")
    if length is None:
        return False
    width = get_positive_number("Width")
    if width is None:
        return False
    print(f"Rectangle area = {length * width:.2f} square units")


def circle_area():
    radius = get_positive_number("Radius")
    if radius is None:
        return False
    print(f"Circle area = {pi * radius ** 2:.2f} square units")


def rectangle_perimeter():
    length = get_positive_number("Length")
    if length is None:
        return False
    width = get_positive_number("Width")
    if width is None:
        return False
    print(f"Rectangle perimeter = {2 * (length + width):.2f} units")


def circle_perimeter():
    radius = get_positive_number("Radius")
    if radius is None:
        return False
    print(f"Circle circumference = {2 * pi * radius:.2f} units")


# Menu JSON stores action names as strings; load_data binds them to functions.
actions = {
    "rectangle_area": rectangle_area,
    "circle_area": circle_area,
    "rectangle_perimeter": rectangle_perimeter,
    "circle_perimeter": circle_perimeter,
}
