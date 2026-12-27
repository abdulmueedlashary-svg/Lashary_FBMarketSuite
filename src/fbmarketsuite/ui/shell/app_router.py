"""
Central Application Startup & Entitlement Router (Spark Mode)
"""

import os
from collections.abc import Callable
from typing import Any, Optional
from PySide6.QtCore import Qt, QThreadPool, QTimer
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QStackedWidget, QLabel, QPushButton, QFrame
)
from fbmarketsuite.auth.auth_service import AuthService
from fbmarketsuite.auth.google_auth import GoogleAuthHandler
from fbmarketsuite.firebase.token_manager import TokenManager
from fbmarketsuite.licensing.account_status import AccountStatus
from fbmarketsuite.licensing.device_service import DeviceService
from fbmarketsuite.models.user import UserProfile
from fbmarketsuite.ui.async_worker import FunctionWorker, WorkerReceiver
from fbmarketsuite.ui.auth.sign_in_page import SignInPage
from fbmarketsuite.ui.auth.sign_up_page import SignUpPage
from fbmarketsuite.ui.auth.verification_page import VerificationPage
from fbmarketsuite.ui.auth.session_restore_page import SessionRestorePage
from fbmarketsuite.ui.entitlement.pending_page import PendingPage
from fbmarketsuite.ui.entitlement.suspended_page import SuspendedPage
from fbmarketsuite.ui.entitlement.expired_page import ExpiredPage
from fbmarketsuite.ui.entitlement.device_limit_page import DeviceLimitPage
from fbmarketsuite.ui.shell.main_shell import MainShell
from fbmarketsuite.ui.shell.qml_shell import QmlMainShell
from fbmarketsuite.utils.sanitizer import sanitize_error_message


class AppRouter(QWidget):
    """
    Central Application Router managing authentication state, identity verification,
    Firestore entitlement checks, and Spark-mode device seat authorization.
    """

    def __init__(self, auth_service: Optional[AuthService] = None, parent=None):
        super().__init__(parent)
        self.auth_service = auth_service or AuthService()
        self.google_auth = GoogleAuthHandler(self.auth_service.config)
        self.current_device_id = DeviceService.generate_device_id()
        self._job_counter = 0
        self._active_jobs: dict[str, int] = {}
        self._workers: dict[int, tuple[FunctionWorker, WorkerReceiver]] = {}
        self._job_timers: dict[int, QTimer] = {}
        # A saved session shows the Welcome/restore page while Firebase checks
        # finish. Give that short-lived window foreground priority only during
        # startup so it cannot be created behind other application windows.
        self._startup_restore_active = bool(TokenManager.get_session().get("uid"))
        if self._startup_restore_active:
            self.setWindowFlag(Qt.WindowStaysOnTopHint, True)
        self.setup_ui()
        self.restore_session_or_show_auth()
        if self._startup_restore_active:
            # Activation is effective only after Qt has created the native
            # Windows handle, so request it on the first event-loop turn.
            QTimer.singleShot(0, self._present_startup_restore)

    def _present_startup_restore(self) -> None:
        """Show the saved-session Welcome page in front during startup."""
        if not self._startup_restore_active:
            return
        self.setWindowOpacity(1.0)
        self.show()
        self.raise_()
        self.activateWindow()

    def _reveal_router(self) -> None:
        """Reveal authentication/entitlement UI after a restore needs it."""
        self._startup_restore_active = False
        # Foreground priority is only for the short Welcome phase. Normal auth
        # and entitlement pages must behave like ordinary application windows.
        self.setWindowFlag(Qt.WindowStaysOnTopHint, False)
        self.setWindowOpacity(1.0)
        self.show()
        self.raise_()
        self.activateWindow()

    def _run_network_task(
        self,
        key: str,
        operation: Callable[[], Any],
        on_success: Callable[[Any], None],
        on_error: Callable[[str], None],
        on_timeout: Callable[[], None],
        timeout_ms: int = 25000,
    ) -> None:
        """Runs one network workflow without blocking Qt's main event loop."""
        self._job_counter += 1
        job_id = self._job_counter
        self._active_jobs[key] = job_id

        worker = FunctionWorker(operation)
        timer = QTimer(self)
        timer.setSingleShot(True)
        self._job_timers[job_id] = timer

        def cleanup() -> None:
            active_timer = self._job_timers.pop(job_id, None)
            if active_timer:
                active_timer.stop()
                active_timer.deleteLater()
            # WorkerReceiver remains a lightweight QObject child of the router;
            # Qt releases it with the window. Avoid deferred deletion while a
            # queued worker signal may still be in flight.
            self._workers.pop(job_id, None)

        def accept_result(result: Any) -> None:
            cleanup()
            if self._active_jobs.get(key) != job_id:
                return
            self._active_jobs.pop(key, None)
            on_success(result)

        def accept_error(error: object) -> None:
            cleanup()
            if self._active_jobs.get(key) != job_id:
                return
            self._active_jobs.pop(key, None)
            on_error(sanitize_error_message(str(error)))

        def timeout() -> None:
            if self._active_jobs.get(key) != job_id:
                return
            self._active_jobs.pop(key, None)
            expired_timer = self._job_timers.pop(job_id, None)
            if expired_timer:
                expired_timer.deleteLater()
            # The underlying request still has its own short urllib timeout. Its
            # late result is ignored, while the UI is released immediately.
            on_timeout()

        receiver = WorkerReceiver(accept_result, accept_error, self)
        self._workers[job_id] = (worker, receiver)
        worker.signals.result.connect(receiver.handle_result, Qt.QueuedConnection)
        worker.signals.error.connect(receiver.handle_error, Qt.QueuedConnection)
        timer.timeout.connect(timeout)
        timer.start(timeout_ms)
        QThreadPool.globalInstance().start(worker)

    def setup_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # Development Mode Banner Indicator
        if self.auth_service.config.is_mock:
            dev_banner = QFrame(self)
            dev_banner.setStyleSheet("background-color: #F59E0B; color: #111827; padding: 4px;")
            b_layout = QHBoxLayout(dev_banner)
            b_layout.setContentsMargins(10, 2, 10, 2)
            dev_label = QLabel("DEVELOPMENT MODE — Running with mock auth and simulated entitlement checks")
            dev_label.setStyleSheet("font-weight: 700; font-size: 11px;")
            b_layout.addStretch()
            b_layout.addWidget(dev_label)
            b_layout.addStretch()
            main_layout.addWidget(dev_banner)

        # Stacked Widget Container
        self.stack = QStackedWidget(self)
        
        # Instantiate Pages
        self.sign_in_page = SignInPage(self)
        self.sign_up_page = SignUpPage(self)
        self.verification_page = VerificationPage(self)
        self.pending_page = PendingPage(self)
        self.suspended_page = SuspendedPage(self)
        self.expired_page = ExpiredPage(self)
        self.device_limit_page = DeviceLimitPage(self)
        # The authenticated workspace is a separate top-level window. Keeping a
        # large nested QStackedWidget inside this entitlement stack can overflow
        # Qt's Windows style-polish recursion when the global theme is applied.
        # QML is the production workspace. The former QWidget shell remains an
        # explicit emergency/development rollback only; there is no silent
        # fallback that could mix two presentation systems during normal use.
        legacy_ui = os.getenv("FBMARKETSUITE_LEGACY_UI", "").strip().casefold() in {
            "1", "true", "yes", "on",
        }
        self.main_shell = MainShell() if legacy_ui else QmlMainShell()
        self.main_placeholder = QWidget(self)
        self.session_restore_page = SessionRestorePage(self)

        self.stack.addWidget(self.sign_in_page)        # 0
        self.stack.addWidget(self.sign_up_page)        # 1
        self.stack.addWidget(self.verification_page)   # 2
        self.stack.addWidget(self.pending_page)        # 3
        self.stack.addWidget(self.suspended_page)      # 4
        self.stack.addWidget(self.expired_page)        # 5
        self.stack.addWidget(self.device_limit_page)   # 6
        self.stack.addWidget(self.main_placeholder)    # 7 (reserved route index)
        self.stack.addWidget(self.session_restore_page)  # 8
        main_layout.addWidget(self.stack)

        # Connect Signals
        self.sign_in_page.sign_in_requested.connect(self.handle_sign_in)
        self.sign_in_page.google_sign_in_requested.connect(self.handle_google_sign_in)
        self.sign_in_page.forgot_password_requested.connect(self.handle_password_reset)
        self.sign_in_page.navigate_to_sign_up.connect(lambda: self.stack.setCurrentIndex(1))

        self.sign_up_page.sign_up_requested.connect(self.handle_sign_up)
        self.sign_up_page.google_sign_in_requested.connect(self.handle_google_sign_in)
        self.sign_up_page.navigate_to_sign_in.connect(lambda: self.stack.setCurrentIndex(0))

        self.verification_page.check_verification_requested.connect(self.handle_check_email_verification)
        self.verification_page.resend_email_requested.connect(self.handle_resend_verification_email)
        self.verification_page.sign_out_requested.connect(self.handle_sign_out)

        self.pending_page.refresh_status_requested.connect(self.handle_refresh_status)
        self.pending_page.sign_out_requested.connect(self.handle_sign_out)
        self.pending_page.plan_selection_requested.connect(self.handle_plan_selection)
        self.pending_page.demo_requested.connect(self.handle_demo_request)

        self.suspended_page.refresh_status_requested.connect(self.handle_refresh_status)
        self.suspended_page.sign_out_requested.connect(self.handle_sign_out)

        self.expired_page.refresh_status_requested.connect(self.handle_refresh_status)
        self.expired_page.sign_out_requested.connect(self.handle_sign_out)

        self.device_limit_page.retry_device_check_requested.connect(self.handle_refresh_status)
        self.device_limit_page.sign_out_requested.connect(self.handle_sign_out)

        self.main_shell.sign_out_requested.connect(self.handle_sign_out)

    def _refresh_current_page(self, index: int):
        page = self.stack.widget(index)
        if page is not None:
            page.setUpdatesEnabled(True)
            page.update()
            self.stack.update()
            QTimer.singleShot(0, page.update)

    def restore_session_or_show_auth(self):
        """Attempts DPAPI-backed secure session restoration on app startup."""
        session = TokenManager.get_session()
        if not session or not session.get("uid"):
            self.stack.setCurrentIndex(0)
            self._reveal_router()
            return

        self.stack.setCurrentWidget(self.session_restore_page)

        def restore_operation():
            ok, verified, message = self.auth_service.check_email_verification_status()
            if not ok:
                return False, None, message

            refreshed_session = TokenManager.get_session()
            user = UserProfile(
                uid=refreshed_session.get("uid", ""),
                email=refreshed_session.get("email", ""),
                display_name=refreshed_session.get("email", "").split("@")[0],
                email_verified=verified,
                status=AccountStatus.PENDING,
            )
            self.auth_service.current_user = user
            if not verified:
                return True, user, "Email verification is still required."

            ok_profile, profile, profile_message = self.auth_service.ensure_pending_profile(user)
            return ok_profile, profile, profile_message

        def restored(result):
            ok, user, message = result
            if ok and user:
                id_token = TokenManager.get_session().get("id_token", "")
                self.route_user_state(user, id_token)
                if not self.main_shell.isVisible():
                    self._reveal_router()
            else:
                self.stack.setCurrentIndex(0)
                self.sign_in_page.show_error(message)
                self._reveal_router()

        def restore_failed(message: str):
            self.stack.setCurrentIndex(0)
            self.sign_in_page.show_error(message)
            self._reveal_router()

        self._run_network_task(
            "restore_session",
            restore_operation,
            restored,
            restore_failed,
            lambda: restore_failed("Session restore timed out. Please sign in again."),
            timeout_ms=35000,
        )

    def handle_sign_in(self, email: str, password: str):
        self._active_jobs.pop("restore_session", None)

        def sign_in_operation():
            success, user, message = self.auth_service.sign_in(email, password)
            if not success or not user:
                return success, user, message
            if user.status == AccountStatus.ACTIVE or user.email_verified:
                ok_profile, profile, profile_message = self.auth_service.ensure_pending_profile(user)
                return ok_profile, profile, profile_message
            return success, user, message

        def signed_in(result):
            self.sign_in_page.set_loading(False)
            success, user, message = result
            if not success or not user:
                self.sign_in_page.show_error(message)
                return
            id_token = TokenManager.get_session().get("id_token", "mock_id_token")
            self.route_user_state(user, id_token)

        def sign_in_failed(message: str):
            self.sign_in_page.set_loading(False)
            self.sign_in_page.show_error(message)

        self._run_network_task(
            "sign_in",
            sign_in_operation,
            signed_in,
            sign_in_failed,
            lambda: sign_in_failed("Sign in timed out. Check your connection and try again."),
            timeout_ms=35000,
        )

    def handle_sign_up(self, name: str, email: str, password: str):
        def signed_up(result):
            self.sign_up_page.set_loading(False)
            success, message = result
            if not success:
                self.sign_up_page.show_error(message)
                return
            self.verification_page.set_user_email(email)
            self.stack.setCurrentIndex(2)

        def sign_up_failed(message: str):
            self.sign_up_page.set_loading(False)
            self.sign_up_page.show_error(message)

        self._run_network_task(
            "sign_up",
            lambda: self.auth_service.sign_up(email, password, name),
            signed_up,
            sign_up_failed,
            lambda: sign_up_failed("Account creation timed out. Check your connection and try again."),
            timeout_ms=25000,
        )

    def handle_google_sign_in(self):
        """Completes Google desktop OAuth without blocking Qt's main thread."""
        self.sign_in_page.hide_error()
        self.sign_up_page.hide_error()
        self.sign_in_page.set_loading(True)
        self.sign_up_page.set_loading(True)

        def operation():
            ok_google, auth_data, google_error = self.google_auth.authenticate_via_system_browser(120)
            if not ok_google:
                return False, None, google_error
            ok_user, user, user_message = self.auth_service.complete_google_sign_in(auth_data)
            if not ok_user or not user or not user.email_verified:
                return ok_user, user, user_message
            return self.auth_service.ensure_pending_profile(user)

        def completed(result):
            self.sign_in_page.set_loading(False)
            self.sign_up_page.set_loading(False)
            success, user, message = result
            if not success or not user:
                self.sign_in_page.show_error(message)
                self.sign_up_page.show_error(message)
                return
            id_token = TokenManager.get_session().get("id_token", "")
            self.route_user_state(user, id_token)

        def failed(message: str):
            self.sign_in_page.set_loading(False)
            self.sign_up_page.set_loading(False)
            self.sign_in_page.show_error(message)
            self.sign_up_page.show_error(message)

        self._run_network_task(
            "google_sign_in",
            operation,
            completed,
            failed,
            lambda: failed("Google Sign-In timed out. Close the browser tab and try again."),
            timeout_ms=130000,
        )

    def handle_password_reset(self, email: str):
        """Sends a real Firebase password-reset email without blocking the UI."""
        def completed(result):
            self.sign_in_page.set_password_reset_loading(False)
            ok, message = result
            if ok:
                self.sign_in_page.show_success("Password reset link sent. Check your Inbox and Spam folders.")
            else:
                self.sign_in_page.show_error(message)

        def failed(message: str):
            self.sign_in_page.set_password_reset_loading(False)
            self.sign_in_page.show_error(message)

        self._run_network_task(
            "password_reset",
            lambda: self.auth_service.send_password_reset(email),
            completed,
            failed,
            lambda: failed("Password reset request timed out. Please try again."),
            timeout_ms=20000,
        )

    def handle_resend_verification_email(self):
        """Triggers email verification resend call."""
        def resent(result):
            ok, message = result
            if ok:
                self.verification_page.start_cooldown(30)
                self.verification_page.show_message("Verification email sent. Check Inbox and Spam.", is_error=False)
            else:
                self.verification_page.set_resending(False)
                self.verification_page.show_message(message, is_error=True)

        def resend_failed(message: str):
            self.verification_page.set_resending(False)
            self.verification_page.show_message(message, is_error=True)

        self._run_network_task(
            "resend_verification",
            self.auth_service.resend_verification_email,
            resent,
            resend_failed,
            lambda: resend_failed("Sending the verification email timed out. Please try again."),
            timeout_ms=25000,
        )

    def handle_check_email_verification(self):
        """Refreshes Firebase identity state via accounts:lookup to inspect emailVerified."""
        if self.auth_service.config.is_mock:
            user = self.auth_service.get_current_user() or UserProfile("mock_uid", "dev@example.com", "Dev User", email_verified=True, status=AccountStatus.PENDING)
            self.route_user_state(user, "mock_token")
            return

        self.verification_page.show_checking()

        def verification_operation():
            ok, is_verified, message = self.auth_service.check_email_verification_status()
            if not ok or not is_verified:
                return ok, is_verified, None, message

            session = TokenManager.get_session()
            user = self.auth_service.get_current_user() or UserProfile(
                uid=session.get("uid", ""),
                email=session.get("email", ""),
                display_name=session.get("email", "").split("@")[0],
                email_verified=True,
                status=AccountStatus.PENDING,
            )
            user.email_verified = True
            ok_profile, profile, profile_message = self.auth_service.ensure_pending_profile(user)
            return ok_profile, True, profile, profile_message

        def verification_complete(result):
            self.verification_page.clear_checking()
            ok, is_verified, user, message = result
            if ok and is_verified and user:
                id_token = TokenManager.get_session().get("id_token", "")
                self.route_user_state(user, id_token)
            elif ok and not is_verified:
                self.verification_page.show_message(
                    "Your email is not verified yet. Open the verification link in your email, then try again.",
                    is_error=True,
                )
            else:
                self.verification_page.show_message(message, is_error=True)

        def verification_failed(message: str):
            self.verification_page.clear_checking()
            self.verification_page.show_message(message, is_error=True)

        self._run_network_task(
            "check_verification",
            verification_operation,
            verification_complete,
            verification_failed,
            lambda: verification_failed("Verification check timed out. Check your connection and try again."),
            timeout_ms=35000,
        )

    def handle_refresh_status(self):
        """Hot re-checks Firestore status without requiring application restart."""
        user = self.auth_service.get_current_user()
        if not user:
            self.stack.setCurrentIndex(0)
            return

        source_page = self.stack.currentWidget()
        if hasattr(source_page, "set_refresh_loading"):
            source_page.set_refresh_loading(True)

        def finish_with_message(message: str, is_error: bool = False):
            if hasattr(source_page, "set_refresh_loading"):
                source_page.set_refresh_loading(False)
            if hasattr(source_page, "show_refresh_message"):
                source_page.show_refresh_message(message, is_error=is_error)

        def refreshed(result):
            ok_profile, profile, error = result
            if ok_profile and profile:
                profile.email = user.email
                profile.email_verified = True
                self.auth_service.current_user = profile
                if profile.status == AccountStatus.PENDING:
                    finish_with_message(
                        "Firebase checked successfully. Your account is still pending owner activation."
                    )
                else:
                    finish_with_message(f"Firebase status updated: {profile.status.value}.")
                id_token = TokenManager.get_session().get("id_token", "mock_id_token")
                self.route_user_state(profile, id_token)
            else:
                finish_with_message(
                    sanitize_error_message(error or "Could not refresh your Firebase account status."),
                    is_error=True,
                )

        def refresh_failed(message: str):
            finish_with_message(message, is_error=True)

        self._run_network_task(
            "refresh_status",
            lambda: self.auth_service.firestore_rest.get_user_profile(
                user.uid, TokenManager.get_session().get("id_token", "mock_id_token")
            ),
            refreshed,
            refresh_failed,
            lambda: refresh_failed("Firebase status check timed out. Please try again."),
            timeout_ms=20000,
        )

    def handle_plan_selection(self, plan_id: str, plan_name: str, seats: int, billing_cycle: str):
        """Stores a constrained customer plan choice, then reloads routing state."""
        self.pending_page.set_plan_save_loading(True)

        def save_and_reload():
            ok_save, message = self.auth_service.save_plan_selection(plan_id, billing_cycle)
            if not ok_save:
                return False, None, message
            session = TokenManager.get_session()
            return self.auth_service.firestore_rest.get_user_profile(
                session.get("uid", ""), session.get("id_token", "")
            )

        def completed(result):
            self.pending_page.set_plan_save_loading(False)
            ok, profile, message = result
            if not ok or not profile:
                self.pending_page.show_plan_save_message(message, is_error=True)
                return

            current_user = self.auth_service.get_current_user()
            if current_user:
                profile.email = current_user.email
            profile.email_verified = True
            self.auth_service.current_user = profile
            self.route_user_state(profile, TokenManager.get_session().get("id_token", ""))
            if profile.status == AccountStatus.PENDING:
                cycle_label = "Annual" if billing_cycle == "annual" else "Monthly"
                self.pending_page.show_plan_save_message(
                    f"Saved to Firebase: {plan_name} • {cycle_label} • {seats} seat(s)."
                )

        def failed(message: str):
            self.pending_page.set_plan_save_loading(False)
            self.pending_page.show_plan_save_message(message, is_error=True)

        self._run_network_task(
            "plan_selection",
            save_and_reload,
            completed,
            failed,
            lambda: failed("Saving the plan timed out. Please try again."),
            timeout_ms=25000,
        )

    def handle_demo_request(self, hours: int = 24):
        """Activates an instant 12h or 24h free trial demo for the user."""
        def operation():
            return self.auth_service.request_demo_activation(hours)

        def completed(result):
            ok, msg = result
            if ok:
                self.handle_refresh_status()
            else:
                self.pending_page.show_plan_save_message(msg, is_error=True)

        def failed(err: str):
            self.pending_page.show_plan_save_message(err, is_error=True)

        self._run_network_task(
            "demo_request",
            operation,
            completed,
            failed,
            lambda: failed("Demo request timed out. Please try again."),
            timeout_ms=20000,
        )

    def handle_sign_out(self):
        self._active_jobs.clear()
        self.auth_service.sign_out()
        self.sign_in_page.set_loading(False)
        self.sign_up_page.set_loading(False)
        self.verification_page.clear_status()
        self.stack.setCurrentIndex(0)
        self.main_shell.hide()
        self._reveal_router()

    def route_user_state(self, user: UserProfile, id_token: str):
        """Central State Router routing users based on authoritative identity & entitlement state."""
        # 1. Authoritative Email Verification Check (bypassed if account is already ACTIVE/approved by admin)
        if user.status != AccountStatus.ACTIVE and not user.email_verified and not self.auth_service.config.is_mock:
            self.verification_page.set_user_email(user.email)
            self.stack.setCurrentIndex(2)
            return

        # 2. Account Lifecycle Status Routing
        if user.status == AccountStatus.PENDING:
            self.pending_page.set_user_profile(user)
            self.stack.setCurrentIndex(3)
        elif user.status == AccountStatus.SUSPENDED:
            self.stack.setCurrentIndex(4)
        elif user.status == AccountStatus.EXPIRED:
            self.stack.setCurrentIndex(5)
        elif user.status == AccountStatus.ACTIVE:
            if user.plan is None:
                user.plan = SubscriptionPlan(
                    plan_id="solo",
                    plan_name="Active Plan",
                    billing_cycle=user.billing_cycle or "monthly"
                )
            if not user.billing_cycle:
                user.billing_cycle = user.plan.billing_cycle or "monthly"
            if user.is_device_authorized(self.current_device_id) or self.auth_service.config.is_mock:
                self.main_shell.setWindowTitle(self.windowTitle())
                self.main_shell.setWindowIcon(self.windowIcon())
                # Keep both native windows on exactly the same screen and
                # geometry so restoring a saved session looks like one smooth
                # transition instead of a small temporary window flashing.
                self.main_shell.setGeometry(self.geometry())
                if self.isMaximized():
                    self.main_shell.showMaximized()
                else:
                    self.main_shell.show()
                self.main_shell.raise_()
                self.main_shell.activateWindow()
                self.hide()
                # Populate only after Windows has created the native workspace
                # window.  Applying the complete profile/theme/layout tree to a
                # hidden top-level widget can overflow Qt's Windows polish stack.
                def finish_workspace_transition() -> None:
                    self.main_shell.set_user_profile(user)
                    if hasattr(self.main_shell, "refresh_workspace"):
                        self.main_shell.refresh_workspace()
                    elif hasattr(self.main_shell, "pages"):
                        self.main_shell.pages["dashboard"].refresh(animate=True)
                    self.main_shell.update()

                QTimer.singleShot(0, finish_workspace_transition)
            else:
                self.device_limit_page.set_user_profile(user)
                self.stack.setCurrentIndex(6)
