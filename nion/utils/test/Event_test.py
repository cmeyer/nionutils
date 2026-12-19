# standard libraries
import logging
import unittest

# local libraries
from nion.utils import Event


class TestEvent(unittest.TestCase):

    def test_raising_listener_acts_as_returning_false(self) -> None:
        event = Event.Event()
        calls: list[str] = list()

        def raise_error() -> bool:
            raise RuntimeError()

        def approve() -> bool:
            calls.append("approve")
            return True

        # an event holds its listeners weakly, so the test keeps them.
        raising_listener = event.listen(raise_error)
        approving_listener = event.listen(approve)
        event.fire()
        self.assertEqual(["approve"], calls)
        self.assertTrue(event.fire_any())
        self.assertFalse(event.fire_all())


if __name__ == '__main__':
    logging.getLogger().setLevel(logging.DEBUG)
    unittest.main()
