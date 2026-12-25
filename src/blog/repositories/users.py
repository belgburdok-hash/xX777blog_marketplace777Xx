from django.contrib.auth.models import User


class UserRepository:
    def create(self, username: str, email: str, password: str) -> User:
        return User.objects.create_user(
            username=username, email=email, password=password
        )

    def active(self, pk: int, *, lock: bool = False) -> User | None:
        users = User.objects.filter(is_active=True)
        if lock:
            users = users.select_for_update()
        return users.filter(pk=pk).first()

    def find(self, username: str, email: str) -> User | None:
        return User.objects.filter(
            username=username, email__iexact=email, is_active=True
        ).first()

    def change_password(self, user: User, password: str) -> None:
        user.set_password(password)
        user.save(update_fields=["password"])
