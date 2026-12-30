def can_manage_account(actor, account):
    """Only the active, authenticated account holder can manage an account."""
    return (
        actor.is_authenticated
        and actor.is_active
        and actor.pk is not None
        and actor.pk == account.pk
    )


def can_manage_repository(actor, repository):
    return can_manage_account(actor, repository.owner)


def collaborator_role(actor, repository):
    if not actor.is_authenticated or not actor.is_active or actor.pk is None:
        return None
    return repository.collaborators.filter(user_id=actor.pk).values_list("role", flat=True).first()


def can_read_repository(actor, repository):
    return (
        not repository.private
        or can_manage_repository(actor, repository)
        or collaborator_role(actor, repository) in {"read", "write"}
    )


def can_write_repository(actor, repository):
    return can_manage_repository(actor, repository) or collaborator_role(actor, repository) == "write"


def can_participate_in_issues(actor, repository):
    return actor.is_authenticated and actor.is_active and can_read_repository(actor, repository)


def can_change_issue_state(actor, repository, issue):
    return can_participate_in_issues(actor, repository) and (
        actor.pk == issue.author_id or can_write_repository(actor, repository)
    )


def can_manage_site(actor):
    return actor.is_authenticated and actor.is_active and actor.is_staff
