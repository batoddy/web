from .models import Job, Proposal


class ScheduleConflictError(Exception):
    """Raised when accepting a proposal would double-book a provider."""


def has_schedule_conflict(provider, job) -> bool:
    """True if the provider already has an accepted/active job sharing a
    date with this job's available_dates."""
    job_dates = set(job.available_dates or [])
    if not job_dates:
        return False
    other_jobs = Job.objects.filter(
        provider=provider, status__in=[Job.Status.ACCEPTED, Job.Status.ACTIVE]
    ).exclude(pk=job.pk)
    for other in other_jobs:
        if job_dates & set(other.available_dates or []):
            return True
    return False


def accept_proposal(proposal: Proposal) -> Job:
    """Customer accepts a proposal: job goes active, rival proposals for
    this job are rejected. Providers may hold multiple active jobs as long
    as their dates don't conflict."""
    job = proposal.job

    if has_schedule_conflict(proposal.provider, job):
        raise ScheduleConflictError(
            "Bu ustanın seçilen tarihlerde çakışan başka bir işi var."
        )

    job.provider = proposal.provider
    job.status = Job.Status.ACTIVE
    job.save(update_fields=["provider", "status", "updated_at"])

    proposal.status = Proposal.Status.ACCEPTED
    proposal.save(update_fields=["status"])

    job.proposals.exclude(pk=proposal.pk).update(status=Proposal.Status.REJECTED)

    return job


def complete_job(job: Job) -> Job:
    job.status = Job.Status.COMPLETED
    job.save(update_fields=["status", "updated_at"])
    return job


def cancel_job(job: Job) -> Job:
    job.status = Job.Status.CANCELLED
    job.save(update_fields=["status", "updated_at"])
    return job
