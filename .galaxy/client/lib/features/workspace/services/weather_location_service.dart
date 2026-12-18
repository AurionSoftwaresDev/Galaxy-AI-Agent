import 'dart:convert';
import 'dart:io';

import 'package:geolocator/geolocator.dart';

class SavedWeatherLocation {
  final String mode;
  final String? query;
  final double? latitude;
  final double? longitude;

  const SavedWeatherLocation({
    required this.mode,
    this.query,
    this.latitude,
    this.longitude,
  });

  factory SavedWeatherLocation.fromJson(Map<String, dynamic> json) =>
      SavedWeatherLocation(
        mode: json['mode'] as String? ?? 'place',
        query: json['query'] as String?,
        latitude: (json['latitude'] as num?)?.toDouble(),
        longitude: (json['longitude'] as num?)?.toDouble(),
      );

  Map<String, dynamic> toJson() => {
        'mode': mode,
        if (query != null) 'query': query,
        if (latitude != null) 'latitude': latitude,
        if (longitude != null) 'longitude': longitude,
      };
}

class WeatherLocationStore {
  Future<SavedWeatherLocation?> load() async {
    try {
      final file = await _file();
      if (!await file.exists()) return null;
      final decoded = jsonDecode(await file.readAsString());
      if (decoded is! Map<String, dynamic>) return null;
      return SavedWeatherLocation.fromJson(decoded);
    } on FileSystemException {
      return null;
    } on FormatException {
      return null;
    }
  }

  Future<void> save(SavedWeatherLocation location) async {
    final file = await _file();
    await file.parent.create(recursive: true);
    await file.writeAsString(jsonEncode(location.toJson()), flush: true);
  }

  Future<File> _file() async {
    final environment = Platform.environment;
    final home = environment['USERPROFILE'] ?? environment['HOME'];
    final root = Platform.isWindows
        ? environment['APPDATA']
        : Platform.isMacOS
            ? (home == null
                ? null
                : '$home${Platform.pathSeparator}Library${Platform.pathSeparator}Application Support')
            : environment['XDG_CONFIG_HOME'] ??
                (home == null ? null : '$home${Platform.pathSeparator}.config');
    if (root == null || root.isEmpty) {
      throw const FileSystemException(
        'Could not locate the user configuration directory.',
      );
    }
    return File(
      '$root${Platform.pathSeparator}Galaxy AI Agent${Platform.pathSeparator}.galaxy${Platform.pathSeparator}server${Platform.pathSeparator}databases${Platform.pathSeparator}weather-location.json',
    );
  }
}

class DeviceWeatherLocation {
  Future<Position> requestPosition() async {
    if (!await Geolocator.isLocationServiceEnabled()) {
      throw const WeatherLocationException(
        'Turn on device location services, then try again.',
      );
    }

    var permission = await Geolocator.checkPermission();
    if (permission == LocationPermission.denied) {
      permission = await Geolocator.requestPermission();
    }
    if (permission == LocationPermission.denied) {
      throw const WeatherLocationException(
        'Location permission was denied. You can still search for a city.',
        permissionDenied: true,
      );
    }
    if (permission == LocationPermission.deniedForever) {
      throw const WeatherLocationException(
        'Location permission is blocked. Allow it in Windows Privacy settings or search for a city.',
        permissionDenied: true,
      );
    }

    return Geolocator.getCurrentPosition(
      locationSettings: const LocationSettings(
        accuracy: LocationAccuracy.medium,
        timeLimit: Duration(seconds: 20),
      ),
    );
  }
}

class WeatherLocationException implements Exception {
  final String message;
  final bool permissionDenied;
  const WeatherLocationException(this.message, {this.permissionDenied = false});

  @override
  String toString() => message;
}
