"""Chain of Responsibility: each tray hands out what it can and passes the rest to the next tray."""

from __future__ import annotations


class AtmError(Exception):
    pass


class InsufficientFundsError(AtmError):
    """The ATM holds less money than requested."""


class CannotDispenseError(AtmError):
    """There is enough money, but the amount cannot be made from the notes left."""


class Tray:
    """One handler of the chain: notes of a single denomination."""

    def __init__(self, denomination: int, count: int):
        if denomination <= 0 or count < 0:
            raise ValueError("denomination must be positive and count non-negative")
        self.denomination = denomination
        self.count = count
        self.next: Tray | None = None

    def set_next(self, tray: Tray) -> Tray:
        """Link the next handler and return it (so that a.set_next(b).set_next(c) works)."""
        self.next = tray
        return tray

    def plan(self, amount: int) -> dict[int, int]:
        """Return {denomination: notes} for ``amount`` without touching the counts.

        Take what you can from this tray and pass the rest to ``self.next``.
        Raise CannotDispenseError if the chain cannot make the amount.

        The tray first tries the most notes of its own denomination (the greedy choice). If the rest
        of the chain cannot make what is left, it tries one note fewer, and so on down to none
        (backtracking). That is what makes 60 = 20 + 20 + 20 work with one 50 and three 20s.
        """
        return self._plan(amount, set())

    def _plan(self, amount: int, failed: set[tuple[int, int]]) -> dict[int, int]:
        """``failed`` remembers (tray, amount) pairs that are known to be impossible, so that a
        hopeless amount does not make the search try every combination again and again."""
        if amount == 0:
            return {}
        key = (id(self), amount)
        if key in failed:
            raise CannotDispenseError(f"cannot make {amount} from the notes left")
        for notes in range(min(self.count, amount // self.denomination), -1, -1):
            rest = amount - notes * self.denomination
            if rest == 0:
                rest_plan: dict[int, int] = {}
            elif self.next is None:
                continue
            else:
                try:
                    rest_plan = self.next._plan(rest, failed)
                except CannotDispenseError:
                    continue
            plan = {self.denomination: notes} if notes else {}
            plan.update(rest_plan)
            return plan
        failed.add(key)
        raise CannotDispenseError(f"cannot make {amount} from the notes left")


class ATM:
    """Builds the chain of trays, largest denomination first.

    withdraw() is all or nothing: the plan is made first without touching the trays, and the notes
    are taken out only when the whole amount can be made, so on any error no note leaves the ATM.
    """

    def __init__(self, cash: dict[int, int]):
        self._trays = [Tray(denomination, count) for denomination, count in sorted(cash.items(), reverse=True)]
        for current, following in zip(self._trays, self._trays[1:]):
            current.set_next(following)
        self._head = self._trays[0] if self._trays else None

    @property
    def balance(self) -> int:
        return sum(tray.denomination * tray.count for tray in self._trays)

    def notes(self) -> dict[int, int]:
        return {tray.denomination: tray.count for tray in self._trays}

    def withdraw(self, amount: int) -> dict[int, int]:
        if isinstance(amount, bool) or not isinstance(amount, int) or amount <= 0:
            raise ValueError(f"amount must be a positive integer, got {amount!r}")
        if amount > self.balance:
            raise InsufficientFundsError(f"requested {amount}, the ATM holds {self.balance}")
        if self._head is None:  # no trays at all, but then the balance is 0 and we raised above
            raise CannotDispenseError("the ATM is empty")
        plan = self._head.plan(amount)
        for tray in self._trays:
            tray.count -= plan.get(tray.denomination, 0)
        return plan
