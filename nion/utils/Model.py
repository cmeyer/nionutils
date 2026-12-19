"""
    Model classes. Useful for bindings.
"""
from __future__ import annotations

# standard libraries
import operator
import typing

# third party libraries
# none

# local libraries

from . import Event
from . import Observable
from . import Stream
from .ReferenceCounting import weak_partial

EqualityOperator = typing.Callable[[typing.Any, typing.Any], bool]

T = typing.TypeVar('T')


class ValueModel(Observable.Observable, typing.Generic[T]):

    def close(self) -> None:
        pass

    @property
    def value(self) -> typing.Optional[T]:
        raise NotImplementedError()

    @value.setter
    def value(self, value: typing.Optional[T]) -> None:
        raise NotImplementedError()


class PropertyModel(ValueModel[T], typing.Generic[T]):
    """Holds a value which can be observed for changes.

    The value can be any type that supports equality test.

    An optional on_value_changed method gets called when the value changes.
    """

    def __init__(self, value: typing.Optional[T] = None, cmp: typing.Optional[typing.Callable[[typing.Optional[T], typing.Optional[T]], bool]] = None):
        super().__init__()
        self.__value = value
        self.__cmp = cmp if cmp else typing.cast(typing.Callable[[typing.Optional[T], typing.Optional[T]], bool], operator.eq)
        self.on_value_changed : typing.Optional[typing.Callable[[typing.Optional[T]], None]] = None

    @property
    def value(self) -> typing.Optional[T]:
        return self.__value

    @value.setter
    def value(self, value: typing.Optional[T]) -> None:
        if self.__value is None:
            not_equal = value is not None
        elif value is None:
            not_equal = self.__value is not None
        else:
            not_equal = not self.__cmp(value, self.__value)
        if not_equal:
            self._set_value(value)
            if self.on_value_changed:
                self.on_value_changed(value)

    def _set_value(self, value: typing.Optional[T]) -> None:
        self.__value = value
        self.notify_property_changed("value")


class StreamValueModel(PropertyModel[T], typing.Generic[T]):
    """Converts a stream to a property model."""

    def __init__(self, value_stream: Stream.AbstractStream[T], value: typing.Optional[T] = None,
                 cmp: typing.Optional[EqualityOperator] = None) -> None:
        super().__init__(value=value, cmp=cmp)
        self.__value_stream = value_stream

        def handle_value(model: StreamValueModel[T], value: typing.Any) -> None:
            model.value = value

        self.__stream_listener = value_stream.value_stream.listen(weak_partial(handle_value, self))

        handle_value(self, value_stream.value)


class PropertyChangedPropertyModel(PropertyModel[T], typing.Generic[T]):
    """Observes a property on another item and makes it a standard property model.

    When the observed property changes, update this value.

    When this value changes, update the observed property.

    TODO: subclass ValueModel when updating to nionutils 5.0
    """

    def __init__(self, observable: Observable.Observable, property_name: str) -> None:
        super().__init__()
        self.__observable = observable
        self.__property_name = property_name
        self.__value = getattr(observable, property_name, None)
        self.__listener = self.__observable.property_changed_event.listen(weak_partial(PropertyChangedPropertyModel.__property_changed, self, observable, property_name))

    @property
    def _observable(self) -> Observable.Observable:
        return self.__observable

    @property
    def _property_name(self) -> str:
        return self.__property_name

    @property
    def value(self) -> typing.Optional[T]:
        return self._get_property_value()

    @value.setter
    def value(self, value: typing.Optional[T]) -> None:
        self._set_property_value(value)

    def _get_property_value(self) -> typing.Optional[T]:
        return getattr(self.__observable, self.__property_name, None)

    def _set_property_value(self, value: typing.Optional[T]) -> None:
        setattr(self.__observable, self.__property_name, value)

    def __property_changed(self, observable: Observable.Observable, property_name: str, property_name_: str) -> None:
        # check if changed property matches property name for this object
        # if so, notify that value changed.
        # this should only be called when the property of the observable notifies its property value changed,
        # so no need for additional change checking here.
        if property_name_ == property_name:
            self.notify_property_changed("value")
