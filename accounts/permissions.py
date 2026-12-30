def can_manage_account(actor, account):
    """Only the active, authenticated account holder can manage an account."""
    return (
        actor.is_authenticated
        and actor.is_active
        and actor.pk is not None
        and actor.pk == account.pk
    )
