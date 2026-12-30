def can_manage_account(actor, account):
    """Only the active, authenticated account holder can manage an account."""
    return (
        actor.is_authenticated
        and actor.is_active
        and actor.pk is not None
        and actor.pk == account.pk
    )


def can_read_repository(actor, repository):
    return not repository.private or can_manage_account(actor, repository.owner)


def can_write_repository(actor, repository):
    return can_manage_account(actor, repository.owner)
