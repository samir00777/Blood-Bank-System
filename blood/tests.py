from django.test import TestCase, Client
from django.urls import reverse
from django.core import mail
from django.contrib.auth.models import User
from blood.models import Stock, Patient, Donor, BloodRequest, BloodDonate
from blood.forms import (
    DonorUserForm, DonorForm, PatientEmailOTPForm, OTPVerificationForm,
    PatientPasswordResetForm, DonorForgotPasswordForm,
    DonorOTPVerificationForm, DonorPasswordResetForm, BloodRequestForm, DonationForm
)


class BloodBankSystemTests(TestCase):
    def setUp(self):
        self.client = Client()
        # Admin user
        self.admin = User.objects.create_superuser(
            username='admin_test',
            password='testpassword123',
            email='admin@test.com'
        )
        # Regular user
        self.regular_user = User.objects.create_user(
            username='regular_test',
            password='testpassword123',
            email='regular@test.com'
        )
        # Stock item
        self.stock_item = Stock.objects.create(bloodgroup='A+', unit=15)

    # ==========================================
    # Task 4: Stock model verification
    # ==========================================
    def test_stock_model_creation(self):
        stock = Stock.objects.get(bloodgroup='A+')
        self.assertEqual(stock.bloodgroup, 'A+')
        self.assertEqual(stock.unit, 15)
        self.assertIn('A+', str(stock))

    # ==========================================
    # Task 5: Admin-only stock list table view
    # ==========================================
    def test_stock_list_view_admin_access(self):
        # Anonymous user should be redirected
        response = self.client.get(reverse('stock_list'))
        self.assertEqual(response.status_code, 302)

        # Admin login and access
        self.client.login(username='admin_test', password='testpassword123')
        response = self.client.get(reverse('stock_list'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Current Stock Table')
        self.assertContains(response, 'A+')
        self.assertContains(response, '15')

    def test_stock_list_view_regular_user_denied(self):
        self.client.login(username='regular_test', password='testpassword123')
        response = self.client.get(reverse('stock_list'))
        self.assertEqual(response.status_code, 302)

    # ==========================================
    # Task 6: Admin add stock entry
    # ==========================================
    def test_add_stock_view(self):
        self.client.login(username='admin_test', password='testpassword123')
        response = self.client.post(reverse('add_stock'), {
            'bloodgroup': 'B+',
            'unit': 20
        })
        self.assertEqual(response.status_code, 302)
        stock_b = Stock.objects.get(bloodgroup='B+')
        self.assertEqual(stock_b.unit, 20)

    # ==========================================
    # Task 1: Update and delete functionality
    # ==========================================
    def test_update_stock_view(self):
        self.client.login(username='admin_test', password='testpassword123')
        response = self.client.post(reverse('update_stock', args=[self.stock_item.pk]), {
            'bloodgroup': 'A+',
            'unit': 30
        })
        self.assertEqual(response.status_code, 302)
        self.stock_item.refresh_from_db()
        self.assertEqual(self.stock_item.unit, 30)

    def test_delete_stock_view(self):
        self.client.login(username='admin_test', password='testpassword123')
        response = self.client.post(reverse('delete_stock', args=[self.stock_item.pk]))
        self.assertEqual(response.status_code, 302)
        self.assertFalse(Stock.objects.filter(pk=self.stock_item.pk).exists())

    # ==========================================
    # Task 3: Patient Registration (User + Patient)
    # ==========================================
    def test_patient_registration(self):
        payload = {
            # User fields
            'first_name': 'John',
            'last_name': 'Doe',
            'username': 'johndoe',
            'email': 'johndoe@example.com',
            'password': 'SecurePassword123!',
            # Patient fields
            'age': 28,
            'bloodgroup': 'O+',
            'disease': 'Severe Anemia',
            'doctorname': 'Dr. Sarah Smith',
            'mobile': '9876543210',
            'address': '123 Main Hospital Road, City',
        }
        response = self.client.post(reverse('patient_register'), payload)
        self.assertEqual(response.status_code, 302)

        # Verify User created
        user = User.objects.get(username='johndoe')
        self.assertEqual(user.first_name, 'John')
        self.assertTrue(user.check_password('SecurePassword123!'))

        # Verify Patient created & linked
        patient = Patient.objects.get(user=user)
        self.assertEqual(patient.bloodgroup, 'O+')
        self.assertEqual(patient.age, 28)
        self.assertEqual(patient.disease, 'Severe Anemia')
        self.assertEqual(patient.doctorname, 'Dr. Sarah Smith')
        self.assertEqual(patient.get_name, 'John Doe')
        self.assertTrue(user.groups.filter(name='PATIENT').exists())

    def test_patient_registration_validation_duplicate_username(self):
        # Create an existing user
        User.objects.create_user(username='existinguser', password='password123', email='exist@example.com')
        payload = {
            'first_name': 'Jane',
            'last_name': 'Doe',
            'username': 'existinguser',
            'email': 'jane@example.com',
            'password': 'Password123!',
            'age': 30,
            'bloodgroup': 'A+',
            'disease': 'Surgery',
            'doctorname': 'Dr. Adams',
            'mobile': '9876543211',
            'address': 'Street 1, City',
        }
        response = self.client.post(reverse('patient_register'), payload)
        self.assertEqual(response.status_code, 200) # Form re-renders with error
        self.assertContains(response, 'This username is already taken')
        self.assertEqual(Patient.objects.filter(user__username='existinguser').count(), 0)

    def test_patient_registration_validation_invalid_mobile(self):
        payload = {
            'first_name': 'Alice',
            'last_name': 'Wonder',
            'username': 'alicew',
            'email': 'alice@example.com',
            'password': 'Password123!',
            'age': 25,
            'bloodgroup': 'B+',
            'disease': 'Checkup',
            'doctorname': 'Dr. Brown',
            'mobile': '12345', # Invalid mobile length
            'address': 'Wonderland',
        }
        response = self.client.post(reverse('patient_register'), payload)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Please enter a valid mobile number')
        self.assertFalse(User.objects.filter(username='alicew').exists())

    def test_patient_registration_validation_invalid_age(self):
        payload = {
            'first_name': 'Bob',
            'last_name': 'Builder',
            'username': 'bobbuild',
            'email': 'bob@example.com',
            'password': 'Password123!',
            'age': 150, # Invalid age > 120
            'bloodgroup': 'AB+',
            'disease': 'Fracture',
            'doctorname': 'Dr. Stone',
            'mobile': '9876543212',
            'address': 'Brick Street',
        }
        response = self.client.post(reverse('patient_register'), payload)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Please enter a valid age between 1 and 120')
        self.assertFalse(User.objects.filter(username='bobbuild').exists())

    # ==========================================
    # Task: Patient Login & Logout Views (Django Auth)
    # ==========================================
    def test_patient_login_success(self):
        # Create a registered patient user
        user = User.objects.create_user(username='patientuser', password='password123')
        Patient.objects.create(
            user=user, age=30, bloodgroup='O+', disease='None',
            doctorname='Dr. Smith', mobile='9876543210', address='City'
        )
        response = self.client.post(reverse('patient_login'), {
            'username': 'patientuser',
            'password': 'password123'
        })
        # Should redirect to patient dashboard
        self.assertRedirects(response, reverse('patient_dashboard'))
        self.assertTrue('_auth_user_id' in self.client.session)

    def test_patient_login_invalid_credentials(self):
        response = self.client.post(reverse('patient_login'), {
            'username': 'wronguser',
            'password': 'wrongpassword'
        })
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Invalid username or password')
        self.assertFalse('_auth_user_id' in self.client.session)

    def test_patient_logout(self):
        user = User.objects.create_user(username='patientlogout', password='password123')
        self.client.login(username='patientlogout', password='password123')
        response = self.client.get(reverse('patient_logout'))
        # Should redirect to patient login
        self.assertRedirects(response, reverse('patient_login'))
        self.assertFalse('_auth_user_id' in self.client.session)

    def test_patient_dashboard_requires_login(self):
        response = self.client.get(reverse('patient_dashboard'))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse('patient_login'), response.url)

    def test_patient_dashboard_non_patient_access_denied(self):
        # Regular user without a patient profile
        regular_user = User.objects.create_user(username='regularperson', password='password123')
        self.client.force_login(regular_user)
        response = self.client.get(reverse('patient_dashboard'), follow=True)
        self.assertRedirects(response, reverse('home'))
        self.assertContains(response, 'Access denied. The patient dashboard is only accessible to registered patients.')

    def test_patient_dashboard_admin_access_redirected(self):
        # Admin user without a patient profile is redirected to stock inventory
        self.client.force_login(self.admin)
        response = self.client.get(reverse('patient_dashboard'), follow=True)
        self.assertRedirects(response, reverse('stock_list'))
        self.assertContains(response, 'Access denied. The patient dashboard is only accessible to registered patients.')


    def test_patient_dashboard_content_and_session(self):
        # Create user and patient profile
        user = User.objects.create_user(username='dashuser', password='password123', first_name='Alex')
        patient = Patient.objects.create(
            user=user, age=35, bloodgroup='A+', disease='Thalassemia',
            doctorname='Dr. Johnson', mobile='9876543299', address='45 Health Ave'
        )
        # Login
        login_resp = self.client.post(reverse('patient_login'), {
            'username': 'dashuser',
            'password': 'password123'
        })
        self.assertRedirects(login_resp, reverse('patient_dashboard'))

        # Verify session state
        self.assertEqual(self.client.session.get('role'), 'patient')
        self.assertEqual(self.client.session.get('patient_id'), patient.id)
        self.assertEqual(self.client.session.get('bloodgroup'), 'A+')

        # Access dashboard
        response = self.client.get(reverse('patient_dashboard'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Welcome, Alex!')
        self.assertContains(response, 'Session Active (Patient)')
        self.assertContains(response, 'A+')
        self.assertContains(response, 'Thalassemia')
        self.assertContains(response, 'Dr. Johnson')
        self.assertContains(response, 'Compatible Donor Groups')

    # ==========================================
    # Task 2: UI responsiveness and Home page
    # ==========================================
    def test_home_page_rendered_with_bootstrap(self):
        response = self.client.get(reverse('home'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Blood Bank Management System')
        self.assertContains(response, 'Current Blood Stock')
        self.assertContains(response, 'cdn.jsdelivr.net/npm/bootstrap@5.3.3')

    # ==========================================
    # Task: Donor Registration View with Validation & DB Save
    # ==========================================
    def test_donor_register_get_renders_form(self):
        response = self.client.get(reverse('donor_register'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Blood Donor Registration Form')
        self.assertContains(response, 'Donor Profile Details')
        self.assertContains(response, 'csrfmiddlewaretoken')

    def test_donor_registration_success(self):
        payload = {
            'first_name': 'David',
            'last_name': 'Donor',
            'username': 'daviddonor',
            'email': 'david.donor@example.com',
            'password': 'SecureDonor123!',
            'bloodgroup': 'O+',
            'address': '742 Evergreen Terrace',
            'mobile': '9876543210',
        }
        response = self.client.post(reverse('donor_register'), payload)
        self.assertRedirects(response, reverse('donor_login'))

        # Check User created and password safely hashed
        user = User.objects.get(username='daviddonor')
        self.assertEqual(user.first_name, 'David')
        self.assertEqual(user.email, 'david.donor@example.com')
        self.assertTrue(user.check_password('SecureDonor123!'))

        # Check DONOR group assigned
        self.assertTrue(user.groups.filter(name='DONOR').exists())

        # Check Donor profile created and linked
        donor = Donor.objects.get(user=user)
        self.assertEqual(donor.bloodgroup, 'O+')
        self.assertEqual(donor.mobile, '9876543210')
        self.assertEqual(donor.address, '742 Evergreen Terrace')
        self.assertEqual(donor.get_name, 'David Donor')

    def test_donor_registration_validation_duplicate_username(self):
        # Create user with same username
        User.objects.create_user(username='existingdonor', email='old@example.com', password='Password123!')

        payload = {
            'first_name': 'New',
            'last_name': 'Donor',
            'username': 'existingdonor',
            'email': 'new@example.com',
            'password': 'Password123!',
            'bloodgroup': 'A+',
            'address': '123 Main St',
            'mobile': '9876543210',
        }
        response = self.client.post(reverse('donor_register'), payload)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'This username is already taken')
        self.assertEqual(Donor.objects.filter(user__username='existingdonor').count(), 0)

    def test_donor_registration_validation_invalid_mobile(self):
        payload = {
            'first_name': 'Frank',
            'last_name': 'Donor',
            'username': 'frankdonor',
            'email': 'frank@example.com',
            'password': 'Password123!',
            'bloodgroup': 'B+',
            'address': '456 Oak Ave',
            'mobile': '12345', # Less than 10 digits
        }
        response = self.client.post(reverse('donor_register'), payload)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Please enter a valid mobile number')
        self.assertFalse(User.objects.filter(username='frankdonor').exists())

    def test_donor_registration_validation_short_password(self):
        payload = {
            'first_name': 'Grace',
            'last_name': 'Donor',
            'username': 'gracedonor',
            'email': 'grace@example.com',
            'password': '123', # Less than 6 characters
            'bloodgroup': 'AB-',
            'address': '789 Pine St',
            'mobile': '9876543210',
        }
        response = self.client.post(reverse('donor_register'), payload)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Password must be at least 6 characters long')
        self.assertFalse(User.objects.filter(username='gracedonor').exists())

    # ==========================================
    # Task: Donor Registration Forms (User & Donor)
    # ==========================================
    def test_donor_user_form_valid(self):
        form_data = {
            'first_name': 'Henry',
            'last_name': 'Ford',
            'username': 'henryford',
            'email': 'henry@example.com',
            'password': 'Password123!',
        }
        form = DonorUserForm(data=form_data)
        self.assertTrue(form.is_valid())

    def test_donor_form_valid(self):
        form_data = {
            'bloodgroup': 'O-',
            'address': '100 Sunset Blvd',
            'mobile': '9876543210',
        }
        form = DonorForm(data=form_data)
        self.assertTrue(form.is_valid())

    def test_donor_form_invalid_mobile(self):
        form_data = {
            'bloodgroup': 'O-',
            'address': '100 Sunset Blvd',
            'mobile': 'invalid123',
        }
        form = DonorForm(data=form_data)
        self.assertFalse(form.is_valid())
        self.assertIn('mobile', form.errors)

    # ==========================================
    # Tasks 1, 2, 3: Donor Authentication & Dashboard Access Control
    # ==========================================
    def test_donor_login_success(self):
        user = User.objects.create_user(username='logindonor', password='Password123!', first_name='Leo')
        donor = Donor.objects.create(user=user, bloodgroup='B+', address='88 River Road', mobile='9876543210')

        response = self.client.post(reverse('donor_login'), {
            'username': 'logindonor',
            'password': 'Password123!',
        })
        self.assertRedirects(response, reverse('donor_dashboard'))
        self.assertEqual(self.client.session.get('role'), 'donor')
        self.assertEqual(self.client.session.get('donor_id'), donor.id)
        self.assertEqual(self.client.session.get('bloodgroup'), 'B+')

    def test_donor_login_invalid_credentials(self):
        response = self.client.post(reverse('donor_login'), {
            'username': 'nonexistent',
            'password': 'wrongpassword',
        })
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Invalid username or password')

    def test_donor_logout(self):
        user = User.objects.create_user(username='logoutdonor', password='Password123!')
        Donor.objects.create(user=user, bloodgroup='A-', address='10 Street', mobile='9876543210')
        self.client.force_login(user)

        response = self.client.get(reverse('donor_logout'))
        self.assertRedirects(response, reverse('donor_login'))
        self.assertFalse('_auth_user_id' in self.client.session)

    def test_donor_dashboard_requires_login(self):
        # Task 3: Unauthenticated user restricted from donor dashboard
        response = self.client.get(reverse('donor_dashboard'))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse('donor_login'), response.url)

    def test_donor_dashboard_non_donor_access_denied(self):
        # Task 3: Authenticated non-donor user restricted from donor dashboard
        non_donor = User.objects.create_user(username='nondonoruser', password='Password123!')
        self.client.force_login(non_donor)

        response = self.client.get(reverse('donor_dashboard'), follow=True)
        self.assertRedirects(response, reverse('home'))
        self.assertContains(response, 'Access denied. The donor dashboard is only accessible to registered donors.')

    def test_donor_dashboard_admin_access_redirected(self):
        # Task 3: Staff/admin accessing donor dashboard redirected to stock list
        self.client.force_login(self.admin)
        response = self.client.get(reverse('donor_dashboard'), follow=True)
        self.assertRedirects(response, reverse('stock_list'))
        self.assertContains(response, 'Access denied. The donor dashboard is only accessible to registered donors.')

    def test_donor_dashboard_content_and_session(self):
        # Task 2: Authenticated donor accesses personalized dashboard
        user = User.objects.create_user(username='activedonor', password='Password123!', first_name='Emma')
        donor = Donor.objects.create(user=user, bloodgroup='O-', address='500 Hope St', mobile='9876543210')

        self.client.force_login(user)
        # Populate session state
        session = self.client.session
        session['role'] = 'donor'
        session['donor_id'] = donor.id
        session['bloodgroup'] = 'O-'
        session.save()

        response = self.client.get(reverse('donor_dashboard'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Welcome, Emma!')
        self.assertContains(response, 'Session Active (Donor)')
        self.assertContains(response, 'O-')
        self.assertContains(response, 'Universal Red Cell Donor')
        self.assertContains(response, '500 Hope St')
        self.assertContains(response, '9876543210')

    # ==========================================
    # Tasks 1, 2 & 3: Patient Email OTP Authentication
    # ==========================================
    def test_patient_email_otp_form_validation(self):
        # Task 1: Create a form where patients can enter their registered email to receive OTP
        user = User.objects.create_user(username='otpuser1', email='otpuser1@example.com', password='Password123!')
        Patient.objects.create(
            user=user, age=30, bloodgroup='B+', disease='None',
            doctorname='Dr. Smith', mobile='9876543210', address='123 Road'
        )

        # Valid registered patient email
        form = PatientEmailOTPForm(data={'email': 'otpuser1@example.com'})
        self.assertTrue(form.is_valid())

        # Non-existent email
        invalid_form = PatientEmailOTPForm(data={'email': 'notfound@example.com'})
        self.assertFalse(invalid_form.is_valid())
        self.assertIn('email', invalid_form.errors)

        # Non-patient user email
        User.objects.create_user(username='regularonly', email='regular@example.com', password='Password123!')
        non_patient_form = PatientEmailOTPForm(data={'email': 'regular@example.com'})
        self.assertFalse(non_patient_form.is_valid())
        self.assertIn('email', non_patient_form.errors)

    def test_otp_verification_form_validation(self):
        # Task 3: Verification form validation
        valid_form = OTPVerificationForm(data={'otp': '654321'})
        self.assertTrue(valid_form.is_valid())

        invalid_form_letters = OTPVerificationForm(data={'otp': 'abc123'})
        self.assertFalse(invalid_form_letters.is_valid())

        invalid_form_length = OTPVerificationForm(data={'otp': '1234'})
        self.assertFalse(invalid_form_length.is_valid())

    def test_patient_request_otp_get(self):
        # Task 1: Form page renders successfully
        response = self.client.get(reverse('patient_request_otp'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Patient OTP Verification')
        self.assertContains(response, 'Send Verification OTP')

    def test_patient_request_otp_generates_random_otp_and_sends_email(self):
        # Task 2: Generate random OTP and send it to the patient's email using Django's email backend
        mail.outbox.clear()
        user = User.objects.create_user(username='patientmail', email='patientmail@example.com', password='Password123!')
        Patient.objects.create(
            user=user, age=40, bloodgroup='O+', disease='Routine',
            doctorname='Dr. Grey', mobile='9876543210', address='Grey Clinic'
        )

        response = self.client.post(reverse('patient_request_otp'), {
            'email': 'patientmail@example.com'
        })
        self.assertRedirects(response, reverse('patient_verify_otp'))

        # Verify email was dispatched via Django email backend
        self.assertEqual(len(mail.outbox), 1)
        sent_email = mail.outbox[0]
        self.assertIn('patientmail@example.com', sent_email.to)
        self.assertIn('Verification OTP', sent_email.subject)

        # Verify 6-digit random OTP generated in session and included in email body
        session_otp = self.client.session.get('patient_otp')
        self.assertIsNotNone(session_otp)
        self.assertEqual(len(session_otp), 6)
        self.assertTrue(session_otp.isdigit())
        self.assertIn(session_otp, sent_email.body)

    def test_patient_verify_otp_get_without_session_redirects(self):
        # Task 3: Direct access without requesting OTP redirects back
        response = self.client.get(reverse('patient_verify_otp'))
        self.assertRedirects(response, reverse('patient_request_otp'))

    def test_patient_verify_otp_invalid_code(self):
        # Task 3: Entering incorrect OTP is rejected
        user = User.objects.create_user(username='otpwrong', email='wrong@example.com', password='Password123!')
        Patient.objects.create(
            user=user, age=22, bloodgroup='A+', disease='Checkup',
            doctorname='Dr. House', mobile='9876543210', address='1 Clinic St'
        )
        session = self.client.session
        session['patient_otp'] = '999888'
        session['otp_user_id'] = user.id
        session['otp_email'] = 'wrong@example.com'
        import time
        session['otp_timestamp'] = time.time()
        session.save()

        response = self.client.post(reverse('patient_verify_otp'), {
            'otp': '111222' # Incorrect code
        })
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Invalid OTP code')
        self.assertFalse('_auth_user_id' in self.client.session)

    def test_patient_verify_otp_success_redirects_to_password_reset(self):
        # Task 1: After successful OTP verification, redirect to password reset page
        user = User.objects.create_user(username='otpsuccess', email='success@example.com', password='Password123!', first_name='Clara')
        patient = Patient.objects.create(
            user=user, age=29, bloodgroup='AB-', disease='None',
            doctorname='Dr. Watson', mobile='9876543210', address='221B Baker St'
        )
        session = self.client.session
        session['patient_otp'] = '456789'
        session['otp_user_id'] = user.id
        session['otp_email'] = 'success@example.com'
        import time
        session['otp_timestamp'] = time.time()
        session.save()

        response = self.client.post(reverse('patient_verify_otp'), {
            'otp': '456789'
        })
        self.assertRedirects(response, reverse('patient_reset_password'))

        # Verify session state for password reset
        self.assertTrue(self.client.session.get('otp_verified_for_reset'))
        self.assertEqual(self.client.session.get('reset_user_id'), user.id)
        # Verify OTP session keys cleared
        self.assertNotIn('patient_otp', self.client.session)
        self.assertNotIn('otp_timestamp', self.client.session)

    def test_patient_verify_otp_expired_code(self):
        # Expired OTP is rejected
        user = User.objects.create_user(username='otpexpired', email='expired@example.com', password='Password123!')
        Patient.objects.create(
            user=user, age=29, bloodgroup='AB-', disease='None',
            doctorname='Dr. Watson', mobile='9876543210', address='221B Baker St'
        )
        session = self.client.session
        session['patient_otp'] = '123456'
        session['otp_user_id'] = user.id
        session['otp_email'] = 'expired@example.com'
        import time
        session['otp_timestamp'] = time.time() - 700 # Expired (>600 seconds)
        session.save()

        response = self.client.post(reverse('patient_verify_otp'), {
            'otp': '123456'
        })
        self.assertRedirects(response, reverse('patient_request_otp'))

    # =========================================================================
    # Task 2: Implement logic to update the patient password securely after reset
    # =========================================================================
    def test_patient_reset_password_unauthorized_access_redirects(self):
        # Direct access to password reset page without OTP verification redirects to request OTP
        response = self.client.get(reverse('patient_reset_password'))
        self.assertRedirects(response, reverse('patient_request_otp'))

    def test_patient_reset_password_get_with_verified_session(self):
        # GET renders reset form when OTP has been verified
        user = User.objects.create_user(username='resetuser1', email='reset1@example.com', password='OldPassword123!')
        session = self.client.session
        session['otp_verified_for_reset'] = True
        session['reset_user_id'] = user.id
        session.save()

        response = self.client.get(reverse('patient_reset_password'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'blood/patient_reset_password.html')

    def test_patient_reset_password_mismatched_passwords(self):
        # Form validation rejects non-matching passwords
        user = User.objects.create_user(username='resetuser2', email='reset2@example.com', password='OldPassword123!')
        session = self.client.session
        session['otp_verified_for_reset'] = True
        session['reset_user_id'] = user.id
        session.save()

        response = self.client.post(reverse('patient_reset_password'), {
            'new_password': 'BrandNewPassword123!',
            'confirm_password': 'DifferentPassword456!'
        })
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Passwords do not match.')

    def test_patient_reset_password_success_updates_password_securely(self):
        # Secure password update using set_password(), resets flags and redirects to login
        from django.contrib.auth import authenticate
        user = User.objects.create_user(username='resetuser3', email='reset3@example.com', password='OldPassword123!')
        session = self.client.session
        session['otp_verified_for_reset'] = True
        session['reset_user_id'] = user.id
        session.save()

        response = self.client.post(reverse('patient_reset_password'), {
            'new_password': 'BrandNewPassword123!',
            'confirm_password': 'BrandNewPassword123!'
        })
        self.assertRedirects(response, reverse('patient_login'))

        # Verify old password no longer works
        self.assertIsNone(authenticate(username='resetuser3', password='OldPassword123!'))
        # Verify new password is valid and securely updated
        updated_user = authenticate(username='resetuser3', password='BrandNewPassword123!')
        self.assertIsNotNone(updated_user)
        self.assertEqual(updated_user.id, user.id)

        # Verify session flags cleared
        self.assertNotIn('otp_verified_for_reset', self.client.session)
        self.assertNotIn('reset_user_id', self.client.session)

    # =========================================================================
    # Task 3: Build a donor forgot password form for email input
    # =========================================================================
    def test_donor_forgot_password_form_validation(self):
        # Donor forgot password form validates registered donor email
        user = User.objects.create_user(username='donoruser1', email='donor1@example.com', password='Password123!')
        Donor.objects.create(
            user=user, bloodgroup='O+', address='123 Street',
            mobile='9876543210'
        )

        # Valid donor email
        form_valid = DonorForgotPasswordForm(data={'email': 'donor1@example.com'})
        self.assertTrue(form_valid.is_valid())

        # Unregistered email
        form_invalid = DonorForgotPasswordForm(data={'email': 'unregistered@example.com'})
        self.assertFalse(form_invalid.is_valid())
        self.assertIn('No registered donor account found with this email address.', form_invalid.errors['email'])

    def test_donor_forgot_password_get_renders_form(self):
        # GET renders donor forgot password page
        response = self.client.get(reverse('donor_forgot_password'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'blood/donor_forgot_password.html')

    def test_donor_forgot_password_post_generates_otp_and_sends_email(self):
        # Task 1: POST with registered donor email generates random OTP, sends email, and redirects to verify page
        mail.outbox = []
        user = User.objects.create_user(username='donoruser2', email='donor2@example.com', password='Password123!', first_name='Robert')
        Donor.objects.create(
            user=user, bloodgroup='B+', address='456 Avenue',
            mobile='9876543211'
        )

        response = self.client.post(reverse('donor_forgot_password'), {
            'email': 'donor2@example.com'
        })
        self.assertRedirects(response, reverse('donor_verify_otp'))

        # Verify email dispatched
        self.assertEqual(len(mail.outbox), 1)
        sent_email = mail.outbox[0]
        self.assertIn('Password Reset OTP', sent_email.subject)
        self.assertEqual(sent_email.to, ['donor2@example.com'])

        # Verify OTP generated in session
        session_otp = self.client.session.get('donor_otp')
        self.assertIsNotNone(session_otp)
        self.assertEqual(len(session_otp), 6)
        self.assertTrue(session_otp.isdigit())
        self.assertIn(session_otp, sent_email.body)
        self.assertEqual(self.client.session.get('donor_reset_user_id'), user.id)
        self.assertEqual(self.client.session.get('donor_otp_email'), 'donor2@example.com')

    # =========================================================================
    # Task 2 (Nov 30): Design OTP verification page for donors
    # =========================================================================
    def test_donor_verify_otp_get_without_session_redirects(self):
        # Direct access without requesting OTP redirects back to donor forgot password page
        response = self.client.get(reverse('donor_verify_otp'))
        self.assertRedirects(response, reverse('donor_forgot_password'))

    def test_donor_verify_otp_get_renders_page(self):
        # GET renders donor OTP verification template when OTP session exists
        user = User.objects.create_user(username='donorotp1', email='donorotp1@example.com', password='Password123!')
        Donor.objects.create(user=user, bloodgroup='A+', address='10 Main St', mobile='9876543210')

        import time
        session = self.client.session
        session['donor_otp'] = '654321'
        session['donor_reset_user_id'] = user.id
        session['donor_otp_email'] = 'donorotp1@example.com'
        session['donor_otp_timestamp'] = time.time()
        session.save()

        response = self.client.get(reverse('donor_verify_otp'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'blood/donor_verify_otp.html')
        self.assertContains(response, 'donorotp1@example.com')

    def test_donor_verify_otp_invalid_code_rejected(self):
        # Incorrect donor OTP is rejected and stays on verification page
        user = User.objects.create_user(username='donorotp2', email='donorotp2@example.com', password='Password123!')
        Donor.objects.create(user=user, bloodgroup='O-', address='20 Oak St', mobile='9876543210')

        import time
        session = self.client.session
        session['donor_otp'] = '777888'
        session['donor_reset_user_id'] = user.id
        session['donor_otp_email'] = 'donorotp2@example.com'
        session['donor_otp_timestamp'] = time.time()
        session.save()

        response = self.client.post(reverse('donor_verify_otp'), {'otp': '111222'})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Invalid OTP code')
        self.assertFalse(self.client.session.get('donor_otp_verified_for_reset', False))

    def test_donor_verify_otp_expired_code_redirects(self):
        # Expired donor OTP (>600s) is rejected and clears session
        user = User.objects.create_user(username='donorotp3', email='donorotp3@example.com', password='Password123!')
        Donor.objects.create(user=user, bloodgroup='B-', address='30 Pine St', mobile='9876543210')

        import time
        session = self.client.session
        session['donor_otp'] = '123456'
        session['donor_reset_user_id'] = user.id
        session['donor_otp_email'] = 'donorotp3@example.com'
        session['donor_otp_timestamp'] = time.time() - 700
        session.save()

        response = self.client.post(reverse('donor_verify_otp'), {'otp': '123456'})
        self.assertRedirects(response, reverse('donor_forgot_password'))
        self.assertNotIn('donor_otp', self.client.session)

    def test_donor_verify_otp_success_redirects_to_reset_password(self):
        # Correct donor OTP marks session verified and redirects to donor password reset form
        user = User.objects.create_user(username='donorotp4', email='donorotp4@example.com', password='Password123!')
        Donor.objects.create(user=user, bloodgroup='AB+', address='40 Elm St', mobile='9876543210')

        import time
        session = self.client.session
        session['donor_otp'] = '345678'
        session['donor_reset_user_id'] = user.id
        session['donor_otp_email'] = 'donorotp4@example.com'
        session['donor_otp_timestamp'] = time.time()
        session.save()

        response = self.client.post(reverse('donor_verify_otp'), {'otp': '345678'})
        self.assertRedirects(response, reverse('donor_reset_password'))
        self.assertTrue(self.client.session.get('donor_otp_verified_for_reset'))
        self.assertEqual(self.client.session.get('donor_reset_user_id'), user.id)
        self.assertNotIn('donor_otp', self.client.session)

    # =========================================================================
    # Task 3 (Nov 30): Create reset password form shown after correct OTP input
    # =========================================================================
    def test_donor_reset_password_unauthorized_redirects(self):
        # Direct access without verified donor OTP redirects to forgot password page
        response = self.client.get(reverse('donor_reset_password'))
        self.assertRedirects(response, reverse('donor_forgot_password'))

    def test_donor_reset_password_get_renders_form_after_otp(self):
        # Verified donor OTP session renders reset password form template
        user = User.objects.create_user(username='donorreset1', email='donorreset1@example.com', password='OldPassword123!')
        session = self.client.session
        session['donor_otp_verified_for_reset'] = True
        session['donor_reset_user_id'] = user.id
        session.save()

        response = self.client.get(reverse('donor_reset_password'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'blood/donor_reset_password.html')

    def test_donor_reset_password_mismatched_passwords_rejected(self):
        # DonorPasswordResetForm rejects non-matching password confirmation
        user = User.objects.create_user(username='donorreset2', email='donorreset2@example.com', password='OldPassword123!')
        session = self.client.session
        session['donor_otp_verified_for_reset'] = True
        session['donor_reset_user_id'] = user.id
        session.save()

        response = self.client.post(reverse('donor_reset_password'), {
            'new_password': 'NewDonorPassword123!',
            'confirm_password': 'MismatchPassword456!'
        })
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Passwords do not match.')

    def test_donor_reset_password_success_updates_password_and_redirects_to_login(self):
        # Submitting matching passwords updates donor password securely and redirects to donor login
        from django.contrib.auth import authenticate
        user = User.objects.create_user(username='donorreset3', email='donorreset3@example.com', password='OldPassword123!')
        session = self.client.session
        session['donor_otp_verified_for_reset'] = True
        session['donor_reset_user_id'] = user.id
        session.save()

        response = self.client.post(reverse('donor_reset_password'), {
            'new_password': 'NewDonorPassword123!',
            'confirm_password': 'NewDonorPassword123!'
        })
        self.assertRedirects(response, reverse('donor_login'))

        # Old password fails, new password authenticates
        self.assertIsNone(authenticate(username='donorreset3', password='OldPassword123!'))
        updated_user = authenticate(username='donorreset3', password='NewDonorPassword123!')
        self.assertIsNotNone(updated_user)
        self.assertEqual(updated_user.id, user.id)

        # Reset session flags cleared
        self.assertNotIn('donor_otp_verified_for_reset', self.client.session)
        self.assertNotIn('donor_reset_user_id', self.client.session)

    # =========================================================================
    # Task 1 (Dec 01): Complete logic for securely updating donor's password
    # =========================================================================
    def test_donor_reset_password_rejects_weak_common_password(self):
        # Enforce Django password strength validation on donor password reset
        from django.contrib.auth import authenticate
        user = User.objects.create_user(username='donorsec1', email='donorsec1@example.com', password='OldPassword123!')
        Donor.objects.create(user=user, bloodgroup='O+', address='100 Sec Ln', mobile='9876543210')

        session = self.client.session
        session['donor_otp_verified_for_reset'] = True
        session['donor_reset_user_id'] = user.id
        session.save()

        response = self.client.post(reverse('donor_reset_password'), {
            'new_password': 'password',
            'confirm_password': 'password'
        })
        self.assertEqual(response.status_code, 200)
        # Old password must remain active because update was rejected
        self.assertIsNotNone(authenticate(username='donorsec1', password='OldPassword123!'))
        self.assertIsNone(authenticate(username='donorsec1', password='password'))

    def test_donor_reset_password_blocks_patient_account_misuse(self):
        # Patient account cannot hijack donor password reset endpoint
        patient_user = User.objects.create_user(username='pat_only', email='patonly@example.com', password='OldPassword123!')
        Patient.objects.create(
            user=patient_user, age=30, bloodgroup='A+', disease='None',
            doctorname='Dr. Strange', mobile='9876543210', address='1 Bleeker St'
        )
        session = self.client.session
        session['donor_otp_verified_for_reset'] = True
        session['donor_reset_user_id'] = patient_user.id
        session.save()

        response = self.client.post(reverse('donor_reset_password'), {
            'new_password': 'HijackPassword123!',
            'confirm_password': 'HijackPassword123!'
        })
        self.assertRedirects(response, reverse('donor_forgot_password'))
        self.assertNotIn('donor_otp_verified_for_reset', self.client.session)

    # =========================================================================
    # Task 2 (Dec 01): Create a form for patients to request blood (age, bloodgroup, reason, unit)
    # =========================================================================
    def test_blood_request_form_fields_and_valid_submission(self):
        # Verify exact required fields and valid validation
        form = BloodRequestForm()
        self.assertEqual(list(form.fields.keys()), ['age', 'bloodgroup', 'reason', 'unit'])

        valid_form = BloodRequestForm(data={
            'age': 34,
            'bloodgroup': 'B+',
            'reason': 'Scheduled cardiac surgery',
            'unit': 3,
        })
        self.assertTrue(valid_form.is_valid())

    def test_blood_request_form_invalid_values(self):
        # Invalid age, short reason, and excessive/zero unit counts fail validation
        invalid_form = BloodRequestForm(data={
            'age': 0,
            'bloodgroup': 'O+',
            'reason': 'ab',
            'unit': 100,
        })
        self.assertFalse(invalid_form.is_valid())
        self.assertIn('age', invalid_form.errors)
        self.assertIn('reason', invalid_form.errors)
        self.assertIn('unit', invalid_form.errors)

    # =========================================================================
    # Task 3 (Dec 01): Display the request form only to logged-in patients
    # =========================================================================
    def test_patient_make_request_anonymous_user_redirects_to_login(self):
        # Anonymous visitors cannot view blood request form and redirect to patient login
        url = reverse('patient_make_request')
        response = self.client.get(url)
        self.assertRedirects(response, f"{reverse('patient_login')}?next={url}")

    def test_patient_make_request_non_patient_users_blocked(self):
        # Logged-in donor is blocked from patient blood request form
        donor_user = User.objects.create_user(username='reqdonor', email='reqdonor@example.com', password='Password123!')
        Donor.objects.create(user=donor_user, bloodgroup='A-', address='12 Donor Way', mobile='9876543210')
        self.client.login(username='reqdonor', password='Password123!')
        response = self.client.get(reverse('patient_make_request'))
        self.assertRedirects(response, reverse('donor_dashboard'))

        # Logged-in admin is redirected away from patient blood request form
        self.client.login(username='admin_test', password='testpassword123')
        response_admin = self.client.get(reverse('patient_make_request'))
        self.assertRedirects(response_admin, reverse('stock_list'))

        # Logged-in regular user without patient role/profile is redirected home
        self.client.login(username='regular_test', password='testpassword123')
        response_regular = self.client.get(reverse('patient_make_request'))
        self.assertRedirects(response_regular, reverse('home'))

    def test_patient_make_request_logged_in_patient_displays_and_saves_request(self):
        # Authenticated patient sees the blood request form and can submit a blood request
        pat_user = User.objects.create_user(username='reqpatient', email='reqpat@example.com', password='Password123!', first_name='Maya')
        patient = Patient.objects.create(
            user=pat_user, age=28, bloodgroup='O+', disease='Anemia',
            doctorname='Dr. Strange', mobile='9876543210', address='55 Care Rd'
        )
        self.client.login(username='reqpatient', password='Password123!')

        # GET displays form pre-populated for patient
        get_resp = self.client.get(reverse('patient_make_request'))
        self.assertEqual(get_resp.status_code, 200)
        self.assertTemplateUsed(get_resp, 'blood/patient_make_request.html')
        self.assertContains(get_resp, 'Blood Request Form')

        # POST saves BloodRequest linked to patient and redirects to confirmation page
        post_resp = self.client.post(reverse('patient_make_request'), {
            'age': 28,
            'bloodgroup': 'O+',
            'reason': 'Emergency transfusion needed',
            'unit': 2,
        })

        saved_req = BloodRequest.objects.filter(patient=patient).first()
        self.assertIsNotNone(saved_req)
        self.assertEqual(saved_req.patient, patient)
        self.assertEqual(saved_req.age, 28)
        self.assertEqual(saved_req.bloodgroup, 'O+')
        self.assertEqual(saved_req.reason, 'Emergency transfusion needed')
        self.assertEqual(saved_req.unit, 2)
        self.assertEqual(saved_req.status, 'Pending')

        self.assertRedirects(
            post_resp,
            reverse('patient_request_confirmation', kwargs={'pk': saved_req.pk})
        )

    # =========================================================================
    # Tasks 1-3 (Dec 02): Link submission to patient, default 'Pending', confirmation redirect
    # =========================================================================
    def test_blood_request_default_status_is_pending(self):
        # Task 2: New BloodRequest defaults to 'Pending' status
        pat_user = User.objects.create_user(username='pendingpat', email='pending@example.com', password='Password123!')
        patient = Patient.objects.create(
            user=pat_user, age=31, bloodgroup='A+', disease='Checkup',
            doctorname='Dr. House', mobile='9876543210', address='10 Care Ave'
        )
        req = BloodRequest.objects.create(
            patient=patient, age=31, bloodgroup='A+', reason='Pre-op prep', unit=1
        )
        self.assertEqual(req.status, 'Pending')
        self.assertEqual(req.patient, patient)

    def test_patient_request_confirmation_displays_success_message_and_details(self):
        # Task 3: Follow redirect shows success message and confirmation template with request details
        pat_user = User.objects.create_user(username='confpat', email='confpat@example.com', password='Password123!', first_name='Nina')
        patient = Patient.objects.create(
            user=pat_user, age=26, bloodgroup='AB+', disease='Trauma',
            doctorname='Dr. Grey', mobile='9876543210', address='99 Mercy Way'
        )
        self.client.login(username='confpat', password='Password123!')

        response = self.client.post(
            reverse('patient_make_request'),
            {
                'age': 26,
                'bloodgroup': 'AB+',
                'reason': 'Urgent surgery reserve',
                'unit': 3,
            },
            follow=True,
        )
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'blood/patient_request_confirmation.html')
        self.assertContains(response, 'submitted successfully')
        self.assertContains(response, 'Blood Request Submitted!')
        self.assertContains(response, 'Urgent surgery reserve')
        self.assertContains(response, 'Pending')

    def test_patient_request_confirmation_blocks_other_patients_and_non_patients(self):
        # Security: Confirmation page only accessible to the owning logged-in patient
        owner_user = User.objects.create_user(username='ownerpat', email='owner@example.com', password='Password123!')
        owner_patient = Patient.objects.create(
            user=owner_user, age=45, bloodgroup='O-', disease='Surgery',
            doctorname='Dr. Watson', mobile='9876543210', address='1 Baker St'
        )
        blood_req = BloodRequest.objects.create(
            patient=owner_patient, age=45, bloodgroup='O-', reason='Hip surgery', unit=2
        )

        other_user = User.objects.create_user(username='otherpat', email='other@example.com', password='Password123!')
        Patient.objects.create(
            user=other_user, age=50, bloodgroup='B+', disease='Checkup',
            doctorname='Dr. Watson', mobile='9876543211', address='2 Baker St'
        )
        conf_url = reverse('patient_request_confirmation', kwargs={'pk': blood_req.pk})

        # Anonymous user redirected to patient_login
        anon_resp = self.client.get(conf_url)
        self.assertRedirects(anon_resp, f"{reverse('patient_login')}?next={conf_url}")

        # Different patient gets 404 (cannot view another patient's request)
        self.client.login(username='otherpat', password='Password123!')
        other_resp = self.client.get(conf_url)
        self.assertEqual(other_resp.status_code, 404)

        # Non-patient donor is blocked and redirected to donor_dashboard
        donor_user = User.objects.create_user(username='confdonor', email='confdonor@example.com', password='Password123!')
        Donor.objects.create(user=donor_user, bloodgroup='A+', address='5 Main St', mobile='9876543212')
        self.client.login(username='confdonor', password='Password123!')
        donor_resp = self.client.get(conf_url)
        self.assertRedirects(donor_resp, reverse('donor_dashboard'))

    def test_navbar_displays_request_blood_only_to_logged_in_patients(self):
        # Anonymous user should NOT see patient blood request link in navbar
        anon_resp = self.client.get(reverse('home'))
        self.assertNotContains(anon_resp, reverse('patient_make_request'))

        # Donor user should NOT see patient blood request link in navbar
        donor_user = User.objects.create_user(username='navdonor', email='navdonor@example.com', password='Password123!')
        Donor.objects.create(user=donor_user, bloodgroup='AB+', address='1 Way', mobile='9876543210')
        self.client.login(username='navdonor', password='Password123!')
        donor_resp = self.client.get(reverse('home'))
        self.assertNotContains(donor_resp, reverse('patient_make_request'))

        # Logged-in patient SHOULD see Request Blood link in navbar
        pat_user = User.objects.create_user(username='navpatient', email='navpat@example.com', password='Password123!')
        Patient.objects.create(
            user=pat_user, age=40, bloodgroup='B-', disease='Surgery',
            doctorname='Dr. Who', mobile='9876543210', address='2 Way'
        )
        self.client.login(username='navpatient', password='Password123!')
        pat_resp = self.client.get(reverse('home'))
        self.assertContains(pat_resp, reverse('patient_make_request'))
        self.assertContains(pat_resp, reverse('patient_request_history'))

    # =========================================================================
    # Tasks 1-3 (Dec 03): Seed mock BloodRequests & Patient Blood Request List View
    # =========================================================================
    def test_seed_blood_requests_command_populates_mock_entries(self):
        # Task 1: Management command creates mock BloodRequest entries with Pending/Approved/Rejected statuses
        from io import StringIO
        from django.core.management import call_command

        out = StringIO()
        call_command('seed_blood_requests', stdout=out)
        self.assertGreaterEqual(BloodRequest.objects.count(), 7)
        self.assertTrue(BloodRequest.objects.filter(status='Pending').exists())
        self.assertTrue(BloodRequest.objects.filter(status='Approved').exists())
        self.assertTrue(BloodRequest.objects.filter(status='Rejected').exists())

        # Verify idempotent second invocation
        count_after_first = BloodRequest.objects.count()
        call_command('seed_blood_requests', stdout=out)
        self.assertEqual(BloodRequest.objects.count(), count_after_first)

    def test_patient_request_history_anonymous_and_non_patients_blocked(self):
        # Task 2: Unauthenticated and non-patient users cannot view patient blood request history
        url = reverse('patient_request_history')
        anon_resp = self.client.get(url)
        self.assertRedirects(anon_resp, f"{reverse('patient_login')}?next={url}")

        donor_user = User.objects.create_user(username='histdonor', email='histdonor@example.com', password='Password123!')
        Donor.objects.create(user=donor_user, bloodgroup='O+', address='1 Donor St', mobile='9876543210')
        self.client.login(username='histdonor', password='Password123!')
        self.assertRedirects(self.client.get(url), reverse('donor_dashboard'))

        self.client.login(username='admin_test', password='testpassword123')
        self.assertRedirects(self.client.get(url), reverse('stock_list'))

    def test_patient_request_history_lists_only_logged_in_patient_requests(self):
        # Task 2: Logged-in patient sees only their own blood requests, not other patients'
        user_a = User.objects.create_user(username='histpat_a', email='pata@example.com', password='Password123!')
        pat_a = Patient.objects.create(
            user=user_a, age=25, bloodgroup='A+', disease='Anemia',
            doctorname='Dr. A', mobile='9876543210', address='1 St'
        )
        user_b = User.objects.create_user(username='histpat_b', email='patb@example.com', password='Password123!')
        pat_b = Patient.objects.create(
            user=user_b, age=35, bloodgroup='AB-', disease='Surgery',
            doctorname='Dr. B', mobile='9876543211', address='2 St'
        )

        BloodRequest.objects.create(patient=pat_a, age=25, bloodgroup='A+', reason='Pat A Own Request', unit=2, status='Pending')
        BloodRequest.objects.create(patient=pat_b, age=35, bloodgroup='AB-', reason='Pat B Private Request', unit=4, status='Approved')

        self.client.login(username='histpat_a', password='Password123!')
        response = self.client.get(reverse('patient_request_history'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'blood/patient_request_history.html')
        self.assertContains(response, 'Pat A Own Request')
        self.assertNotContains(response, 'Pat B Private Request')

    def test_patient_request_history_displays_bloodgroup_unit_date_and_statuses(self):
        # Task 3: List displays bloodgroup, unit, date, and statuses (Pending, Approved, Rejected)
        pat_user = User.objects.create_user(username='statpat', email='statpat@example.com', password='Password123!')
        patient = Patient.objects.create(
            user=pat_user, age=32, bloodgroup='O+', disease='Recovery',
            doctorname='Dr. Care', mobile='9876543210', address='50 Ward St'
        )
        req1 = BloodRequest.objects.create(patient=patient, age=32, bloodgroup='O+', reason='Reason One', unit=2, status='Pending')
        req2 = BloodRequest.objects.create(patient=patient, age=32, bloodgroup='A-', reason='Reason Two', unit=3, status='Approved')
        req3 = BloodRequest.objects.create(patient=patient, age=32, bloodgroup='B+', reason='Reason Three', unit=1, status='Rejected')

        self.client.login(username='statpat', password='Password123!')
        response = self.client.get(reverse('patient_request_history'))
        self.assertEqual(response.status_code, 200)

        # Bloodgroup & units
        self.assertContains(response, 'O+')
        self.assertContains(response, '2 Unit(s)')
        self.assertContains(response, 'A-')
        self.assertContains(response, '3 Unit(s)')
        self.assertContains(response, 'B+')
        self.assertContains(response, '1 Unit(s)')

        # Formatted date year present
        self.assertContains(response, str(req1.requested_at.year))
        self.assertContains(response, f'#REQ-{req1.id}')
        self.assertContains(response, f'#REQ-{req2.id}')
        self.assertContains(response, f'#REQ-{req3.id}')

        # All 3 statuses rendered with Bootstrap color classes
        self.assertContains(response, 'Pending')
        self.assertContains(response, 'bg-warning text-dark')
        self.assertContains(response, 'Approved')
        self.assertContains(response, 'bg-success text-white')
        self.assertContains(response, 'Rejected')
        self.assertContains(response, 'bg-danger text-white')

    # =========================================================================
    # Tasks 1-4 (Dec 04): Bootstrap Pagination, Status Color Codes, Donation Form
    # =========================================================================
    def test_patient_request_history_bootstrap_pagination(self):
        # Task 1: Bootstrap-based pagination splits >5 requests across pages
        pat_user = User.objects.create_user(username='pagepat', email='pagepat@example.com', password='Password123!')
        patient = Patient.objects.create(
            user=pat_user, age=29, bloodgroup='A+', disease='Surgery',
            doctorname='Dr. Page', mobile='9876543210', address='1 Page Ave'
        )
        for idx in range(1, 8):
            BloodRequest.objects.create(
                patient=patient, age=29, bloodgroup='A+',
                reason=f'Paginated Reason {idx}', unit=1, status='Pending'
            )

        self.client.login(username='pagepat', password='Password123!')

        # Page 1 should show 5 items and Bootstrap pagination UI
        page1 = self.client.get(reverse('patient_request_history'))
        self.assertEqual(page1.status_code, 200)
        self.assertEqual(len(page1.context['page_obj']), 5)
        self.assertContains(page1, 'class="pagination')
        self.assertContains(page1, '?page=2')
        self.assertContains(page1, 'Page 1 of 2')

        # Page 2 should show remaining 2 items
        page2 = self.client.get(f"{reverse('patient_request_history')}?page=2")
        self.assertEqual(page2.status_code, 200)
        self.assertEqual(len(page2.context['page_obj']), 2)
        self.assertContains(page2, 'Page 2 of 2')

    def test_donation_form_fields_and_validation(self):
        # Task 3: DonationForm exposes exact fields ['age', 'bloodgroup', 'disease', 'unit']
        form = DonationForm()
        self.assertEqual(list(form.fields.keys()), ['age', 'bloodgroup', 'disease', 'unit'])

        valid_form = DonationForm(data={
            'age': 26,
            'bloodgroup': 'O+',
            'disease': 'Nothing',
            'unit': 2,
        })
        self.assertTrue(valid_form.is_valid())

        invalid_form = DonationForm(data={
            'age': 16, # Under 18
            'bloodgroup': 'O+',
            'disease': '   ', # Blank
            'unit': 15, # Over 10
        })
        self.assertFalse(invalid_form.is_valid())
        self.assertIn('age', invalid_form.errors)
        self.assertIn('disease', invalid_form.errors)
        self.assertIn('unit', invalid_form.errors)

    def test_donor_donate_blood_view_authenticated_donor_only(self):
        # Task 3: Donation view restricted to logged-in donors and persists BloodDonate record
        donate_url = reverse('donor_donate_blood')
        anon_resp = self.client.get(donate_url)
        self.assertRedirects(anon_resp, f"{reverse('donor_login')}?next={donate_url}")

        # Logged-in patient is blocked
        pat_user = User.objects.create_user(username='don_pat_blk', email='dpb@example.com', password='Password123!')
        Patient.objects.create(
            user=pat_user, age=28, bloodgroup='B+', disease='None',
            doctorname='Dr. X', mobile='9876543210', address='1 St'
        )
        self.client.login(username='don_pat_blk', password='Password123!')
        self.assertRedirects(self.client.get(donate_url), reverse('patient_dashboard'))

        # Logged-in donor renders form and saves BloodDonate entry
        donor_user = User.objects.create_user(username='gooddonor', email='gd@example.com', password='Password123!')
        donor = Donor.objects.create(user=donor_user, bloodgroup='AB-', address='7 Donate St', mobile='9876543210')
        self.client.login(username='gooddonor', password='Password123!')

        get_resp = self.client.get(donate_url)
        self.assertEqual(get_resp.status_code, 200)
        self.assertTemplateUsed(get_resp, 'blood/donor_donate_blood.html')

        post_resp = self.client.post(donate_url, {
            'age': 30,
            'bloodgroup': 'AB-',
            'disease': 'Nothing',
            'unit': 2,
        })
        self.assertRedirects(post_resp, donate_url)

        saved_donation = BloodDonate.objects.filter(donor=donor).first()
        self.assertIsNotNone(saved_donation)
        self.assertEqual(saved_donation.age, 30)
        self.assertEqual(saved_donation.bloodgroup, 'AB-')
        self.assertEqual(saved_donation.disease, 'Nothing')
        self.assertEqual(saved_donation.unit, 2)
        self.assertEqual(saved_donation.status, 'Pending')





