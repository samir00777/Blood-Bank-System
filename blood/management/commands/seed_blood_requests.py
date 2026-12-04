from django.contrib.auth.models import Group, User
from django.core.management.base import BaseCommand
from blood.models import BloodRequest, Patient


class Command(BaseCommand):
    """
    Task 1: Ensure that the BloodRequest table has mock/manual entries for testing.
    Usage: python manage.py seed_blood_requests
    """
    help = 'Populate the BloodRequest table with mock test entries covering Pending, Approved, and Rejected statuses.'

    def handle(self, *args, **options):
        patient = Patient.objects.first()

        # Create a sample patient if none exists yet
        if not patient:
            user, created = User.objects.get_or_create(
                username='sample_patient',
                defaults={
                    'email': 'sample_patient@example.com',
                    'first_name': 'Aarav',
                    'last_name': 'Sharma',
                },
            )
            if created:
                user.set_password('PatientPass123!')
                user.save()
                patient_group, _ = Group.objects.get_or_create(name='PATIENT')
                user.groups.add(patient_group)

            patient, _ = Patient.objects.get_or_create(
                user=user,
                defaults={
                    'age': 29,
                    'bloodgroup': 'O+',
                    'disease': 'Scheduled Surgery',
                    'doctorname': 'Dr. Mehta',
                    'address': '42 Health Avenue, City Center',
                    'mobile': '9876543210',
                },
            )

        sample_requests = [
            {
                'age': patient.age,
                'bloodgroup': 'O+',
                'reason': 'Emergency trauma transfusion support',
                'unit': 2,
                'status': 'Pending',
            },
            {
                'age': patient.age,
                'bloodgroup': 'A+',
                'reason': 'Pre-operative cardiac surgery reserve',
                'unit': 3,
                'status': 'Approved',
            },
            {
                'age': patient.age,
                'bloodgroup': 'B-',
                'reason': 'Post-surgery hemoglobin recovery',
                'unit': 1,
                'status': 'Rejected',
            },
            {
                'age': patient.age,
                'bloodgroup': 'AB+',
                'reason': 'Routine anemia treatment unit',
                'unit': 2,
                'status': 'Pending',
            },
            {
                'age': patient.age,
                'bloodgroup': 'O-',
                'reason': 'ICU trauma emergency unit',
                'unit': 4,
                'status': 'Approved',
            },
            {
                'age': patient.age,
                'bloodgroup': 'A-',
                'reason': 'Scheduled orthopedic procedure',
                'unit': 2,
                'status': 'Pending',
            },
            {
                'age': patient.age,
                'bloodgroup': 'B+',
                'reason': 'Duplicate pre-admission request',
                'unit': 1,
                'status': 'Rejected',
            },
        ]

        created_count = 0
        for entry in sample_requests:
            _, created = BloodRequest.objects.get_or_create(
                patient=patient,
                bloodgroup=entry['bloodgroup'],
                reason=entry['reason'],
                defaults={
                    'age': entry['age'],
                    'unit': entry['unit'],
                    'status': entry['status'],
                },
            )
            if created:
                created_count += 1

        total_count = BloodRequest.objects.count()
        self.stdout.write(
            self.style.SUCCESS(
                f'Seeded {created_count} new BloodRequest mock entries for {patient.get_name}. Total BloodRequests: {total_count}'
            )
        )
