class InstallerException implements Exception {
  final String message;

  const InstallerException(this.message);

  @override
  String toString() => message;
}
