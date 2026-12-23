from prototype import Cat, Dog, needs_dog, same_type


def reject_widened_animal_pair(dog: Dog, cat: Cat) -> None:
    needs_dog(same_type(dog, cat))  # expect-error
