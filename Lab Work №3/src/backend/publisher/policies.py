from .domain import Account, PublicationError


class AccessPolicy:
    def require_publisher(self, account: Account | None) -> None:
        if account is None or not account.active or account.role != "publisher":
            raise PublicationError(
                "forbidden", "Выпуск главы доступен только активному издателю"
            )
