import 'package:flutter/material.dart';

import '../services/url_launcher_service.dart';
import '../theme/app_theme.dart';
import '../widgets/ambient_background.dart';
import '../widgets/contact_support_dialog.dart';
import '../widgets/glass_card.dart';

class SignInPage extends StatefulWidget {
  const SignInPage({
    super.key,
    required this.onSignIn,
    this.onSignUp,
    this.onSignInWithGoogle,
    this.busy = false,
    this.initialErrorMessage = '',
  });

  final Future<String?> Function(String email, String password) onSignIn;
  final Future<String?> Function(String name, String email, String password)? onSignUp;
  final Future<String?> Function()? onSignInWithGoogle;
  final bool busy;
  final String initialErrorMessage;

  @override
  State<SignInPage> createState() => _SignInPageState();
}

class _SignInPageState extends State<SignInPage> {
  final _nameCtrl = TextEditingController();
  final _emailCtrl = TextEditingController();
  final _passCtrl = TextEditingController();
  final _confirmPassCtrl = TextEditingController();

  bool _isSignUpMode = false;
  bool _obscurePassword = true;
  bool _obscureConfirm = true;
  bool _isLoading = false;
  String _errorMessage = '';
  String _infoMessage = '';

  @override
  void initState() {
    super.initState();
    if (widget.initialErrorMessage.isNotEmpty) {
      _errorMessage = _formatAuthError(widget.initialErrorMessage);
    }
  }

  @override
  void dispose() {
    _nameCtrl.dispose();
    _emailCtrl.dispose();
    _passCtrl.dispose();
    _confirmPassCtrl.dispose();
    super.dispose();
  }

  String _formatAuthError(String raw) {
    final text = raw
        .replaceFirst('Exception: ', '')
        .replaceFirst('Bad state: ', '')
        .replaceFirst('StateError: ', '')
        .trim();
    if (text.contains('USER_DISABLED') ||
        text.contains('user disabled') ||
        text.contains('disabled') ||
        text.contains('user account has been disabled')) {
      return 'This account has been disabled or suspended. Please contact support on WhatsApp.';
    }
    if (text.contains('Account suspended') || text.contains('suspended')) {
      return 'Your account has been suspended by administration. Please contact support on WhatsApp.';
    }
    if (text.contains('INVALID_LOGIN_CREDENTIALS') ||
        text.contains('INVALID_PASSWORD') ||
        text.contains('EMAIL_NOT_FOUND') ||
        text.contains('INVALID_CREDENTIALS') ||
        text.contains('Email and password are required') ||
        text.contains('Authentication failed') ||
        text.contains('invalid_credentials')) {
      return 'Invalid email or password. Please check your credentials.';
    }
    if (text.contains('EMAIL_EXISTS')) {
      return 'An account with this email address already exists. Please sign in instead.';
    }
    if (text.contains('WEAK_PASSWORD')) {
      return 'Password is too weak. Please use at least 6 characters.';
    }
    if (text.contains('INVALID_EMAIL')) {
      return 'Please enter a valid email address.';
    }
    if (text.contains('TOO_MANY_ATTEMPTS_TRY_LATER')) {
      return 'Too many failed attempts. Please try again later.';
    }
    if (text.contains('NETWORK_TIMEOUT') ||
        text.contains('NETWORK_UNAVAILABLE') ||
        text.contains('NETWORK_REQUEST_FAILED') ||
        text.contains('SocketException')) {
      return 'Cannot connect to authentication server. Please check your internet connection.';
    }
    if (text.contains('Google Sign-In was cancelled') ||
        text.contains('access_denied')) {
      return 'Google Sign-In was cancelled.';
    }
    if (text.contains('timed out')) {
      return 'Authentication request timed out. Please try again.';
    }
    return text.isEmpty ? 'Authentication failed. Please check your credentials.' : text;
  }

  Future<void> _handleSignIn() async {
    final email = _emailCtrl.text.trim();
    final password = _passCtrl.text;
    if (email.isEmpty || password.isEmpty) {
      setState(() {
        _errorMessage = 'Please enter your email and password.';
        _infoMessage = '';
      });
      return;
    }

    setState(() {
      _isLoading = true;
      _errorMessage = '';
      _infoMessage = '';
    });

    try {
      final error = await widget.onSignIn(email, password);
      if (!mounted) return;
      if (error != null) {
        setState(() {
          _isLoading = false;
          _errorMessage = _formatAuthError(error);
        });
      }
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _isLoading = false;
        _errorMessage = _formatAuthError(e.toString());
      });
    } finally {
      if (mounted) {
        setState(() => _isLoading = false);
      }
    }
  }

  Future<void> _handleSignUp() async {
    final onSignUp = widget.onSignUp;
    if (onSignUp == null) return;

    final name = _nameCtrl.text.trim();
    final email = _emailCtrl.text.trim();
    final password = _passCtrl.text;
    final confirm = _confirmPassCtrl.text;

    if (name.isEmpty) {
      setState(() {
        _errorMessage = 'Please enter your full name.';
        _infoMessage = '';
      });
      return;
    }
    if (email.isEmpty || !email.contains('@')) {
      setState(() {
        _errorMessage = 'Please enter a valid email address.';
        _infoMessage = '';
      });
      return;
    }
    if (password.length < 6) {
      setState(() {
        _errorMessage = 'Password must be at least 6 characters long.';
        _infoMessage = '';
      });
      return;
    }
    if (password != confirm) {
      setState(() {
        _errorMessage = 'Passwords do not match.';
        _infoMessage = '';
      });
      return;
    }

    setState(() {
      _isLoading = true;
      _errorMessage = '';
      _infoMessage = '';
    });

    try {
      final error = await onSignUp(name, email, password);
      if (!mounted) return;
      if (error != null) {
        setState(() {
          _isLoading = false;
          _errorMessage = _formatAuthError(error);
        });
      } else {
        setState(() {
          _isLoading = false;
          _infoMessage = 'Account created successfully! Verification email sent.';
        });
      }
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _isLoading = false;
        _errorMessage = _formatAuthError(e.toString());
      });
    } finally {
      if (mounted) {
        setState(() => _isLoading = false);
      }
    }
  }

  Future<void> _handleGoogleSignIn() async {
    final googleSignIn = widget.onSignInWithGoogle;
    if (googleSignIn == null) return;

    setState(() {
      _isLoading = true;
      _errorMessage = '';
      _infoMessage = 'Opening your browser for secure Google authentication...';
    });

    try {
      final error = await googleSignIn();
      if (!mounted) return;
      if (error != null) {
        setState(() {
          _isLoading = false;
          _errorMessage = _formatAuthError(error);
          _infoMessage = '';
        });
      }
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _isLoading = false;
        _errorMessage = _formatAuthError(e.toString());
        _infoMessage = '';
      });
    } finally {
      if (mounted) {
        setState(() => _isLoading = false);
      }
    }
  }

  void _handleUnauthenticatedDemo() {
    setState(() {
      _errorMessage = '';
      _infoMessage =
          'Account Required: An active user account is required to activate demo trials. '
          'Please sign in or create an account to request trial access.';
    });
  }

  @override
  Widget build(BuildContext context) {
    final isLight = Theme.of(context).brightness == Brightness.light;

    return Scaffold(
      body: AmbientBackground(
        child: Center(
          child: SingleChildScrollView(
            padding: const EdgeInsets.symmetric(horizontal: 24, vertical: 32),
            child: ConstrainedBox(
              constraints: const BoxConstraints(maxWidth: 440),
              child: GlassCard(
                borderRadius: 24,
                padding: const EdgeInsets.all(32),
                child: Column(
                  mainAxisSize: MainAxisSize.min,
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [
                    Center(
                      child: Image.asset(
                        'assets/brand/app_icon.png',
                        width: 88,
                        height: 88,
                        fit: BoxFit.contain,
                      ),
                    ),
                    const SizedBox(height: 20),
                    Text(
                      _isSignUpMode ? 'Create Account' : 'OmniSeller',
                      textAlign: TextAlign.center,
                      style: TextStyle(
                        fontSize: 22,
                        fontWeight: FontWeight.w700,
                        letterSpacing: -0.4,
                        color: isLight ? OmniSellerLightTokens.text : AppColors.textPrimary,
                      ),
                    ),
                    const SizedBox(height: 6),
                    Text(
                      _isSignUpMode
                          ? 'Register your account to access Firebase sync and automation tools.'
                          : 'Sign in to access your Facebook Marketplace automation workspace.',
                      textAlign: TextAlign.center,
                      style: const TextStyle(
                        fontSize: 12,
                        color: AppColors.textMuted,
                        height: 1.4,
                      ),
                    ),
                    const SizedBox(height: 20),

                    // Tab Selector: Sign In / Create Account
                    Container(
                      decoration: BoxDecoration(
                        color: isLight
                            ? OmniSellerLightTokens.surfaceInset
                            : Colors.white.withValues(alpha: 0.05),
                        borderRadius: BorderRadius.circular(12),
                        border: Border.all(
                          color: isLight ? OmniSellerLightTokens.border : AppColors.border,
                        ),
                      ),
                      padding: const EdgeInsets.all(3),
                      child: Row(
                        children: [
                          Expanded(
                            child: InkWell(
                              onTap: _isLoading
                                  ? null
                                  : () => setState(() {
                                        _isSignUpMode = false;
                                        _errorMessage = '';
                                        _infoMessage = '';
                                      }),
                              borderRadius: BorderRadius.circular(9),
                              child: Container(
                                padding: const EdgeInsets.symmetric(vertical: 8),
                                decoration: BoxDecoration(
                                  color: !_isSignUpMode
                                      ? AppColors.primary.withValues(alpha: 0.45)
                                      : Colors.transparent,
                                  borderRadius: BorderRadius.circular(9),
                                ),
                                child: Text(
                                  'Sign In',
                                  textAlign: TextAlign.center,
                                  style: TextStyle(
                                    fontSize: 12,
                                    fontWeight: !_isSignUpMode ? FontWeight.w700 : FontWeight.w600,
                                    color: !_isSignUpMode
                                        ? Colors.white
                                        : (isLight ? OmniSellerLightTokens.textSecondary : AppColors.textMuted),
                                  ),
                                ),
                              ),
                            ),
                          ),
                          Expanded(
                            child: InkWell(
                              onTap: _isLoading
                                  ? null
                                  : () => setState(() {
                                        _isSignUpMode = true;
                                        _errorMessage = '';
                                        _infoMessage = '';
                                      }),
                              borderRadius: BorderRadius.circular(9),
                              child: Container(
                                padding: const EdgeInsets.symmetric(vertical: 8),
                                decoration: BoxDecoration(
                                  color: _isSignUpMode
                                      ? AppColors.primary.withValues(alpha: 0.45)
                                      : Colors.transparent,
                                  borderRadius: BorderRadius.circular(9),
                                ),
                                child: Text(
                                  'Create Account',
                                  textAlign: TextAlign.center,
                                  style: TextStyle(
                                    fontSize: 12,
                                    fontWeight: _isSignUpMode ? FontWeight.w700 : FontWeight.w600,
                                    color: _isSignUpMode
                                        ? Colors.white
                                        : (isLight ? OmniSellerLightTokens.textSecondary : AppColors.textMuted),
                                  ),
                                ),
                              ),
                            ),
                          ),
                        ],
                      ),
                    ),
                    const SizedBox(height: 20),

                    if (_errorMessage.isNotEmpty) ...[
                      Container(
                        padding: const EdgeInsets.symmetric(
                          horizontal: 14,
                          vertical: 10,
                        ),
                        decoration: BoxDecoration(
                          color: const Color(0x33EF4444),
                          borderRadius: BorderRadius.circular(12),
                          border: Border.all(
                            color: const Color(0x66EF4444),
                          ),
                        ),
                        child: Row(
                          children: [
                            const Icon(
                              Icons.error_outline_rounded,
                              size: 18,
                              color: Color(0xFFFCA5A5),
                            ),
                            const SizedBox(width: 10),
                            Expanded(
                              child: Text(
                                _errorMessage,
                                style: const TextStyle(
                                  fontSize: 12,
                                  color: Color(0xFFFCA5A5),
                                  fontWeight: FontWeight.w600,
                                ),
                              ),
                            ),
                          ],
                        ),
                      ),
                      const SizedBox(height: 16),
                    ],
                    if (_infoMessage.isNotEmpty) ...[
                      Container(
                        padding: const EdgeInsets.symmetric(
                          horizontal: 14,
                          vertical: 10,
                        ),
                        decoration: BoxDecoration(
                          color: const Color(0x2600E5FF),
                          borderRadius: BorderRadius.circular(12),
                          border: Border.all(
                            color: const Color(0x5500E5FF),
                          ),
                        ),
                        child: Row(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            const Icon(
                              Icons.info_outline_rounded,
                              size: 18,
                              color: AppColors.cyan,
                            ),
                            const SizedBox(width: 10),
                            Expanded(
                              child: Text(
                                _infoMessage,
                                style: const TextStyle(
                                  fontSize: 12,
                                  color: AppColors.cyan,
                                  fontWeight: FontWeight.w600,
                                  height: 1.35,
                                ),
                              ),
                            ),
                          ],
                        ),
                      ),
                      const SizedBox(height: 16),
                    ],

                    if (_isSignUpMode) ...[
                      // Full Name
                      TextField(
                        controller: _nameCtrl,
                        keyboardType: TextInputType.name,
                        enabled: !_isLoading && !widget.busy,
                        decoration: const InputDecoration(
                          labelText: 'Full Name',
                          prefixIcon: Icon(Icons.badge_outlined, size: 18),
                        ),
                        onChanged: (_) {
                          if (_errorMessage.isNotEmpty) setState(() => _errorMessage = '');
                        },
                        onSubmitted: (_) => _handleSignUp(),
                      ),
                      const SizedBox(height: 14),
                    ],

                    // Email Address
                    TextField(
                      controller: _emailCtrl,
                      keyboardType: TextInputType.emailAddress,
                      enabled: !_isLoading && !widget.busy,
                      decoration: const InputDecoration(
                        labelText: 'Email Address',
                        prefixIcon: Icon(Icons.email_outlined, size: 18),
                      ),
                      onChanged: (_) {
                        if (_errorMessage.isNotEmpty) setState(() => _errorMessage = '');
                      },
                      onSubmitted: (_) => _isSignUpMode ? _handleSignUp() : _handleSignIn(),
                    ),
                    const SizedBox(height: 14),

                    // Password
                    TextField(
                      controller: _passCtrl,
                      obscureText: _obscurePassword,
                      enabled: !_isLoading && !widget.busy,
                      decoration: InputDecoration(
                        labelText: _isSignUpMode ? 'Password (min 6 characters)' : 'Password',
                        prefixIcon: const Icon(
                          Icons.lock_outline_rounded,
                          size: 18,
                        ),
                        suffixIcon: IconButton(
                          icon: Icon(
                            _obscurePassword
                                ? Icons.visibility_off_rounded
                                : Icons.visibility_rounded,
                            size: 18,
                            color: AppColors.textMuted,
                          ),
                          onPressed: () => setState(
                            () => _obscurePassword = !_obscurePassword,
                          ),
                        ),
                      ),
                      onChanged: (_) {
                        if (_errorMessage.isNotEmpty) setState(() => _errorMessage = '');
                      },
                      onSubmitted: (_) => _isSignUpMode ? _handleSignUp() : _handleSignIn(),
                    ),

                    if (_isSignUpMode) ...[
                      const SizedBox(height: 14),
                      // Confirm Password
                      TextField(
                        controller: _confirmPassCtrl,
                        obscureText: _obscureConfirm,
                        enabled: !_isLoading && !widget.busy,
                        decoration: InputDecoration(
                          labelText: 'Confirm Password',
                          prefixIcon: const Icon(
                            Icons.lock_reset_rounded,
                            size: 18,
                          ),
                          suffixIcon: IconButton(
                            icon: Icon(
                              _obscureConfirm
                                  ? Icons.visibility_off_rounded
                                  : Icons.visibility_rounded,
                              size: 18,
                              color: AppColors.textMuted,
                            ),
                            onPressed: () => setState(
                              () => _obscureConfirm = !_obscureConfirm,
                            ),
                          ),
                        ),
                        onChanged: (_) {
                          if (_errorMessage.isNotEmpty) setState(() => _errorMessage = '');
                        },
                        onSubmitted: (_) => _handleSignUp(),
                      ),
                    ],

                    const SizedBox(height: 22),
                    FilledButton(
                      onPressed: _isLoading || widget.busy
                          ? null
                          : (_isSignUpMode ? _handleSignUp : _handleSignIn),
                      style: FilledButton.styleFrom(
                        padding: const EdgeInsets.symmetric(vertical: 14),
                        shape: RoundedRectangleBorder(
                          borderRadius: BorderRadius.circular(12),
                        ),
                      ),
                      child: _isLoading || widget.busy
                          ? const SizedBox(
                              width: 18,
                              height: 18,
                              child: CircularProgressIndicator(
                                strokeWidth: 2,
                                color: Colors.white,
                              ),
                            )
                          : Row(
                              mainAxisAlignment: MainAxisAlignment.center,
                              children: [
                                Icon(
                                  _isSignUpMode ? Icons.person_add_rounded : Icons.login_rounded,
                                  size: 18,
                                ),
                                const SizedBox(width: 8),
                                Text(
                                  _isSignUpMode ? 'Create Account' : 'Sign In',
                                  style: const TextStyle(
                                    fontSize: 14,
                                    fontWeight: FontWeight.w700,
                                  ),
                                ),
                              ],
                            ),
                    ),
                    if (widget.onSignInWithGoogle != null) ...[
                      const SizedBox(height: 12),
                      OutlinedButton(
                        onPressed: _isLoading || widget.busy
                            ? null
                            : _handleGoogleSignIn,
                        style: OutlinedButton.styleFrom(
                          padding: const EdgeInsets.symmetric(vertical: 13),
                          backgroundColor: isLight
                              ? OmniSellerLightTokens.surface
                              : Colors.white.withValues(alpha: 0.04),
                          side: BorderSide(
                            color: isLight
                                ? OmniSellerLightTokens.border
                                : Colors.white.withValues(alpha: 0.15),
                          ),
                          shape: RoundedRectangleBorder(
                            borderRadius: BorderRadius.circular(12),
                          ),
                        ),
                        child: Row(
                          mainAxisAlignment: MainAxisAlignment.center,
                          children: [
                            const Icon(
                              Icons.g_mobiledata_rounded,
                              size: 24,
                              color: Color(0xFF4285F4),
                            ),
                            const SizedBox(width: 6),
                            Text(
                              'Continue with Google',
                              style: TextStyle(
                                fontSize: 13,
                                fontWeight: FontWeight.w600,
                                color: isLight ? OmniSellerLightTokens.text : AppColors.textPrimary,
                              ),
                            ),
                          ],
                        ),
                      ),
                    ],

                    if (!_isSignUpMode) ...[
                      const SizedBox(height: 14),
                      OutlinedButton.icon(
                        onPressed: _isLoading || widget.busy
                            ? null
                            : _handleUnauthenticatedDemo,
                        icon: const Icon(
                          Icons.bolt_rounded,
                          size: 16,
                          color: OmniSellerBrand.orange,
                        ),
                        label: const Text(
                          'Activate 24h Free Demo',
                          style: TextStyle(
                            color: OmniSellerBrand.orange,
                            fontWeight: FontWeight.w700,
                          ),
                        ),
                        style: OutlinedButton.styleFrom(
                          padding: const EdgeInsets.symmetric(vertical: 12),
                          side: BorderSide(color: OmniSellerBrand.orange.withValues(alpha: 0.5)),
                          shape: RoundedRectangleBorder(
                            borderRadius: BorderRadius.circular(12),
                          ),
                        ),
                      ),
                    ],

                    const SizedBox(height: 16),
                    Center(
                      child: TextButton.icon(
                        onPressed: () => ContactSupportDialog.show(context),
                        icon: const Icon(
                          Icons.support_agent_rounded,
                          size: 16,
                          color: AppColors.textMuted,
                        ),
                        label: const Text(
                          'Need an account or assistance? Contact Support',
                          style: TextStyle(
                            fontSize: 11,
                            color: AppColors.textMuted,
                            fontWeight: FontWeight.w600,
                          ),
                        ),
                      ),
                    ),
                    Center(
                      child: Wrap(
                        alignment: WrapAlignment.center,
                        spacing: 12,
                        runSpacing: 4,
                        children: [
                          TextButton.icon(
                            onPressed: () => UrlLauncherService.openBrowser(
                              'https://lasharyfbmarketsuite.pages.dev',
                            ),
                            icon: const Icon(
                              Icons.language_rounded,
                              size: 14,
                              color: AppColors.cyan,
                            ),
                            label: const Text(
                              'Official Website: lasharyfbmarketsuite.pages.dev',
                              style: TextStyle(
                                fontSize: 11,
                                color: AppColors.cyan,
                                fontWeight: FontWeight.w600,
                              ),
                            ),
                          ),
                          TextButton.icon(
                            onPressed: () => UrlLauncherService.openBrowser(
                              'https://lasharysoftwares.online',
                            ),
                            icon: const Icon(
                              Icons.business_rounded,
                              size: 14,
                              color: AppColors.violet,
                            ),
                            label: const Text(
                              'Developer Website: lasharysoftwares.online',
                              style: TextStyle(
                                fontSize: 11,
                                color: AppColors.violet,
                                fontWeight: FontWeight.w600,
                              ),
                            ),
                          ),
                        ],
                      ),
                    ),
                    const SizedBox(height: 10),
                    const Text(
                      'OmniSeller is an independent marketplace productivity tool.',
                      textAlign: TextAlign.center,
                      style: TextStyle(
                        fontSize: 10,
                        color: Color(0x6694A3B8),
                      ),
                    ),
                  ],
                ),
              ),
            ),
          ),
        ),
      ),
    );
  }
}
