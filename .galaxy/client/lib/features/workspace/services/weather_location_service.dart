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
        'Location permission is blocked. Allow it in your system privacy settings or search for a city.',
        permissionDenied: true,
      );
    }

    return Geolocator.getCurrentPosition(
      locationSettings: const LocationSettings(
        accuracy: LocationAccuracy.medium,
        timeLimit: Duration(seconds: 12),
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
