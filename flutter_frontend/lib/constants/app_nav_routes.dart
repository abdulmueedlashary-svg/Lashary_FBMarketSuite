/// Centralized Navigation Route Indices for OmniSeller.
///
/// Keeps sidebar items, command palette actions, dashboard cards,
/// and quick action buttons strictly synchronized across the application.
abstract final class AppNavRoutes {
  // MAIN
  static const int dashboard = 0;

  // MARKETPLACE
  static const int accounts = 1;
  static const int itemListings = 2;
  static const int vehicleListings = 3;
  static const int propertyListings = 4;
  static const int inventory = 5;

  // AUTOMATION
  static const int campaigns = 6;
  static const int fbIdCreator = 7;
  static const int autoClicker = 8;
  static const int smsVerification = 9;
  static const int likeAndComment = 10;
  static const int scrapeData = 11;
  static const int idWarmup = 12;
  static const int autoReply = 13;
  static const int ultraAiTools = 14;

  // MONITORING
  static const int jobHistory = 15;
  static const int analytics = 16;
  static const int logs = 17;
  static const int diagnostics = 18;

  // SYSTEM
  static const int maintenance = 19;
  static const int help = 20;
  static const int settings = 21;

  // COMMERCIAL EXPANSION
  static const int payPerCall = 22;
  static const int groupSuite = 23;
  static const int aiVideoStudio = 24;
}
