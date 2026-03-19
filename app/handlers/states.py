from enum import IntEnum, auto


class AddTransactionStates(IntEnum):
    WAITING_AMOUNT = auto()
    WAITING_CATEGORY = auto()
    WAITING_DESCRIPTION = auto()


class AddCategoryStates(IntEnum):
    WAITING_NAME = auto()
