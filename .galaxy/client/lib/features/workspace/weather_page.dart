import 'dart:async';
import 'dart:math' as math;

import 'package:flutter/material.dart';

import '../../theme/galaxy_theme.dart';
import 'services/weather_location_service.dart';

class WeatherPage extends StatefulWidget {
  final Map<String, dynamic>? snapshot;
  final Future<void> Function(String location) onRefresh;
  final Future<Map<String, dynamic>?> Function() onLoadLocation;
  final Future<bool> Function(Map<String, dynamic>) onSaveLocation;

  const WeatherPage({
    super.key,
    required this.snapshot,
    required this.onRefresh,
    required this.onLoadLocation,
    required this.onSaveLocation,
  });

  @override
  State<WeatherPage> createState() => _WeatherPageState();
}

class _WeatherPageState extends State<WeatherPage>
    with SingleTickerProviderStateMixin {
  late final TextEditingController _locationController;
  late final AnimationController _ambientController;
  final ScrollController _hourlyScrollController = ScrollController();
  final DeviceWeatherLocation _deviceWeatherLocation = DeviceWeatherLocation();
  bool _loading = false;
  bool _locationLoading = false;
  String? _locationMessage;
  String? _deviceCoordinateQuery;
  double? _deviceLatitude;
  double? _deviceLongitude;

  @override
  void initState() {
    super.initState();
    final place = widget.snapshot?['location'] as Map?;
    _locationController = TextEditingController(
      text: '${place?['name'] ?? ''}',
    );
    _ambientController = AnimationController(
      vsync: this,
      duration: const Duration(seconds: 12),
    )..repeat(reverse: true);
    WidgetsBinding.instance.addPostFrameCallback((_) {
      unawaited(_initializeLocation());
    });
  }

  @override
  void didUpdateWidget(covariant WeatherPage oldWidget) {
    super.didUpdateWidget(oldWidget);
    final place = widget.snapshot?['location'] as Map?;
    final name = place?['name'] as String?;
    if (name != null &&
        name.isNotEmpty &&
        oldWidget.snapshot?['location'] != widget.snapshot?['location']) {
      _locationController.text = name;
    }
  }

  @override
  void dispose() {
    _locationController.dispose();
    _ambientController.dispose();
    _hourlyScrollController.dispose();
    super.dispose();
  }

  Future<void> _loadWeather() async {
    final enteredLocation = _locationController.text.trim();
    final usingDeviceLocation =
        enteredLocation == 'Current location' && _deviceCoordinateQuery != null;
    final place = usingDeviceLocation
        ? _deviceCoordinateQuery!
        : enteredLocation;
    if (place.isEmpty || _loading || _locationLoading) return;
    setState(() => _loading = true);
    try {
      final saved = await widget.onSaveLocation(
        SavedWeatherLocation(
          mode: usingDeviceLocation ? 'device' : 'place',
          query: place,
          latitude: usingDeviceLocation ? _deviceLatitude : null,
          longitude: usingDeviceLocation ? _deviceLongitude : null,
        ).toJson(),
      );
      if (mounted) {
        setState(
          () => _locationMessage = saved
              ? 'Saved this location on the backend.'
              : 'Could not save the location preference on the backend.',
        );
      }
      await widget.onRefresh(place);
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  Future<void> _initializeLocation() async {
    try {
      final response = await widget.onLoadLocation();
      if (!mounted) return;
      final rawLocation = response?['location'];
      final saved = rawLocation is Map
          ? SavedWeatherLocation.fromJson(
              Map<String, dynamic>.from(rawLocation),
            )
          : null;
      if (saved?.mode == 'place' && (saved?.query?.isNotEmpty ?? false)) {
        _locationController.text = saved!.query!;
        setState(
          () =>
              _locationMessage = 'Loaded your saved location from the backend.',
        );
        await widget.onRefresh(saved.query!);
        return;
      }
      if (saved?.mode == 'device') {
        final query =
            saved?.query ??
            (saved?.latitude != null && saved?.longitude != null
                ? '${saved!.latitude!.toStringAsFixed(5)},${saved.longitude!.toStringAsFixed(5)}'
                : null);
        if (query != null && query.isNotEmpty) {
          _deviceCoordinateQuery = query;
          _deviceLatitude = saved?.latitude;
          _deviceLongitude = saved?.longitude;
          _locationController.text = 'Current location';
          setState(() {
            _loading = true;
            _locationMessage = 'Using your saved device location.';
          });
          try {
            await widget.onRefresh(query);
          } finally {
            if (mounted) setState(() => _loading = false);
          }
          return;
        }
      }
      if (saved?.mode == 'denied') {
        setState(
          () => _locationMessage = 'Location permission is off. Tap the location button to try again, or search for a city.',
        );
        return;
      }
      await _detectCurrentLocation();
    } catch (_) {
      if (mounted) {
        setState(
          () => _locationMessage =
              'Could not read the saved location. You can search for a city.',
        );
      }
    }
  }

  Future<void> _detectCurrentLocation() async {
    if (_locationLoading) return;
    setState(() {
      _locationLoading = true;
      _locationMessage = 'Requesting device location permission…';
    });
    try {
      final position = await _deviceWeatherLocation.requestPosition();
      if (!mounted) return;
      final latitude = position.latitude;
      final longitude = position.longitude;
      final query =
          '${latitude.toStringAsFixed(5)},${longitude.toStringAsFixed(5)}';
      _deviceCoordinateQuery = query;
      _deviceLatitude = latitude;
      _deviceLongitude = longitude;
      final saved = await widget.onSaveLocation(
        SavedWeatherLocation(
          mode: 'device',
          query: query,
          latitude: latitude,
          longitude: longitude,
        ).toJson(),
      );
      if (!mounted) return;
      _locationController.text = 'Current location';
      await widget.onRefresh(query);
      if (mounted) {
        setState(
          () => _locationMessage = saved
              ? 'Using your device location. Saved on the backend.'
              : 'Using your device location. Could not save it on the backend.',
        );
      }
    } on WeatherLocationException catch (error) {
      if (error.permissionDenied) {
        await widget.onSaveLocation(
          const SavedWeatherLocation(mode: 'denied').toJson(),
        );
      }
      if (mounted) setState(() => _locationMessage = error.message);
    } catch (_) {
      if (mounted) {
        setState(
          () => _locationMessage =
              'Could not detect your location. Search for a city or retry.',
        );
      }
    } finally {
      if (mounted) setState(() => _locationLoading = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final palette = Theme.of(context).extension<GalaxyPalette>()!;
    final weather = widget.snapshot;
    final current = weather?['current_weather'] as Map? ?? const {};
    final daily = weather?['daily_forecast'] as Map? ?? const {};
    final hourly = weather?['hourly_forecast'] as Map? ?? const {};
    final air = weather?['air_quality'] as Map? ?? const {};
    final place = weather?['location'] as Map? ?? const {};
    final ready =
        weather?['success'] == true &&
        weather?['status'] != 'location_not_found';
    final code = (current['weather_code'] as num?)?.toInt();
    final condition = _condition(code, current['is_day'] != 0);
    final temperature = _number(current['temperature_2m']);
    final high = _first(daily['temperature_2m_max']);
    final low = _first(daily['temperature_2m_min']);
    final aqi = _number(air['us_aqi']);

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        _heading(context, palette),
        const SizedBox(height: 22),
        _locationBar(context, palette, place),
        const SizedBox(height: 18),
        if (weather == null)
          _emptyState(context, palette)
        else if (!ready)
          _errorState(
            context,
            palette,
            '${weather['status'] ?? 'Weather provider is unavailable.'}',
          )
        else ...[
          _currentCard(
            context,
            palette,
            place,
            current,
            condition,
            temperature,
            high,
            low,
          ),
          const SizedBox(height: 14),
          _hourlyCard(context, palette, hourly, current['time']),
          const SizedBox(height: 14),
          _forecastCard(context, palette, daily),
          const SizedBox(height: 14),
          _detailsCard(context, palette, current, air, aqi),
          const SizedBox(height: 14),
          _sunCard(context, palette, daily),
          const SizedBox(height: 12),
          Text(
            '${weather['attribution'] ?? 'Weather data provided by Open-Meteo.'}',
            style: TextStyle(color: palette.textSecondary, fontSize: 11),
          ),
        ],
      ],
    );
  }

  Widget _heading(BuildContext context, GalaxyPalette palette) => Column(
    crossAxisAlignment: CrossAxisAlignment.start,
    children: [
      Text(
        'Weather',
        style: TextStyle(
          color: palette.textPrimary,
          fontSize: 28,
          fontWeight: FontWeight.w700,
        ),
      ),
      const SizedBox(height: 5),
      Text(
        'Live conditions, forecast and air quality for your location.',
        style: TextStyle(color: palette.textSecondary, fontSize: 13),
      ),
    ],
  );

  Widget _locationBar(BuildContext context, GalaxyPalette palette, Map place) {
    return LayoutBuilder(
      builder: (context, constraints) {
        final search = TextField(
          controller: _locationController,
          textInputAction: TextInputAction.search,
          onSubmitted: (_) => _loadWeather(),
          onChanged: (value) {
            if (value != 'Current location') {
              _deviceCoordinateQuery = null;
              _deviceLatitude = null;
              _deviceLongitude = null;
            }
          },
          style: TextStyle(color: palette.textPrimary),
          decoration: InputDecoration(
            prefixIcon: Icon(Icons.location_on_rounded, color: palette.accent),
            hintText: 'Search city or location',
            hintStyle: TextStyle(color: palette.textSecondary),
            filled: true,
            fillColor: palette.panel,
            border: OutlineInputBorder(
              borderRadius: BorderRadius.circular(14),
              borderSide: BorderSide(color: palette.border),
            ),
            enabledBorder: OutlineInputBorder(
              borderRadius: BorderRadius.circular(14),
              borderSide: BorderSide(color: palette.border),
            ),
            contentPadding: const EdgeInsets.symmetric(vertical: 15),
            suffixIcon: IconButton(
              tooltip: 'Use my device location',
              onPressed: _locationLoading ? null : _detectCurrentLocation,
              icon: _locationLoading
                  ? const SizedBox(
                      width: 17,
                      height: 17,
                      child: CircularProgressIndicator(strokeWidth: 2),
                    )
                  : Icon(Icons.my_location_rounded, color: palette.accent),
            ),
          ),
        );
        final button = FilledButton.icon(
          onPressed: _loading || _locationLoading ? null : _loadWeather,
          icon: _loading || _locationLoading
              ? const SizedBox(
                  width: 16,
                  height: 16,
                  child: CircularProgressIndicator(strokeWidth: 2),
                )
              : const Icon(Icons.search_rounded, size: 18),
          label: Text(
            _locationLoading
                ? 'Locating'
                : _loading
                ? 'Loading'
                : 'Update',
          ),
          style: FilledButton.styleFrom(
            padding: const EdgeInsets.symmetric(horizontal: 18, vertical: 16),
          ),
        );
        return Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            constraints.maxWidth < 520
                ? Column(
                    crossAxisAlignment: CrossAxisAlignment.stretch,
                    children: [search, const SizedBox(height: 8), button],
                  )
                : Row(
                    children: [
                      Expanded(child: search),
                      const SizedBox(width: 10),
                      button,
                    ],
                  ),
            if (place['name'] != null || _locationMessage != null) ...[
              const SizedBox(height: 7),
              Text(
                _locationMessage ??
                    '${place['name']}${place['admin1'] == null ? '' : ', ${place['admin1']}'}${place['country'] == null ? '' : ', ${place['country']}'}',
                style: TextStyle(color: palette.textSecondary, fontSize: 11),
              ),
            ],
          ],
        );
      },
    );
  }

  Widget _currentCard(
    BuildContext context,
    GalaxyPalette palette,
    Map place,
    Map current,
    ({String label, IconData icon}) condition,
    double? temperature,
    double? high,
    double? low,
  ) {
    return AnimatedBuilder(
      animation: _ambientController,
      builder: (context, child) => Container(
        width: double.infinity,
        padding: const EdgeInsets.all(24),
        decoration: BoxDecoration(
          borderRadius: BorderRadius.circular(24),
          gradient: LinearGradient(
            begin: Alignment(_ambientController.value - 1, -1),
            end: Alignment(1 - _ambientController.value, 1),
            colors: [
              palette.panel,
              Color.lerp(palette.panel, palette.accent, .20)!,
              palette.surface,
            ],
          ),
          border: Border.all(color: palette.border),
        ),
        child: child,
      ),
      child: LayoutBuilder(
        builder: (context, constraints) {
          final compact = constraints.maxWidth < 560;
          final hero = Row(
            crossAxisAlignment: CrossAxisAlignment.center,
            children: [
              Icon(
                condition.icon,
                size: compact ? 58 : 78,
                color: palette.accent,
              ),
              const SizedBox(width: 16),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      '${place['name'] ?? _locationController.text}',
                      maxLines: 1,
                      overflow: TextOverflow.ellipsis,
                      style: TextStyle(
                        color: palette.textPrimary,
                        fontSize: compact ? 19 : 22,
                        fontWeight: FontWeight.w600,
                      ),
                    ),
                    const SizedBox(height: 4),
                    Text(
                      condition.label,
                      style: TextStyle(
                        color: palette.textSecondary,
                        fontSize: 14,
                      ),
                    ),
                  ],
                ),
              ),
              Text(
                temperature == null ? '—°' : '${temperature.round()}°',
                style: TextStyle(
                  color: palette.textPrimary,
                  fontSize: compact ? 54 : 72,
                  fontWeight: FontWeight.w300,
                  letterSpacing: -3,
                ),
              ),
            ],
          );
          return Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              hero,
              const SizedBox(height: 18),
              Wrap(
                spacing: 18,
                runSpacing: 8,
                children: [
                  if (low != null || high != null)
                    _inlineMetric(
                      palette,
                      Icons.arrow_downward_rounded,
                      'Low ${low?.round() ?? '—'}°',
                    ),
                  if (low != null || high != null)
                    _inlineMetric(
                      palette,
                      Icons.arrow_upward_rounded,
                      'High ${high?.round() ?? '—'}°',
                    ),
                  if (current['apparent_temperature'] != null)
                    _inlineMetric(
                      palette,
                      Icons.thermostat_rounded,
                      'Feels like ${_number(current['apparent_temperature'])?.round()}°',
                    ),
                ],
              ),
            ],
          );
        },
      ),
    );
  }

  Widget _inlineMetric(GalaxyPalette palette, IconData icon, String label) =>
      Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          Icon(icon, size: 14, color: palette.accent),
          const SizedBox(width: 4),
          Text(
            label,
            style: TextStyle(
              color: palette.textPrimary,
              fontSize: 12,
              fontWeight: FontWeight.w600,
            ),
          ),
        ],
      );

  Widget _forecastCard(BuildContext context, GalaxyPalette palette, Map daily) {
    final dates = daily['time'] as List? ?? const [];
    final codes = daily['weather_code'] as List? ?? const [];
    final highs = daily['temperature_2m_max'] as List? ?? const [];
    final lows = daily['temperature_2m_min'] as List? ?? const [];
    final rain = daily['precipitation_probability_max'] as List? ?? const [];
    return _card(
      context,
      palette,
      title: '3-day forecast',
      icon: Icons.calendar_view_week_rounded,
      child: dates.isEmpty
          ? Text(
              'Forecast is unavailable.',
              style: TextStyle(color: palette.textSecondary),
            )
          : SingleChildScrollView(
              scrollDirection: Axis.horizontal,
              child: Row(
                children: List.generate(dates.length, (index) {
                  final date = DateTime.tryParse('${dates[index]}');
                  final day = index == 0
                      ? 'Today'
                      : date == null
                      ? 'Day ${index + 1}'
                      : _weekday(date.weekday);
                  final weather = _condition(
                    index < codes.length
                        ? (codes[index] as num?)?.toInt()
                        : null,
                    true,
                  );
                  final low = index < lows.length ? _number(lows[index]) : null;
                  final high = index < highs.length
                      ? _number(highs[index])
                      : null;
                  final probability = index < rain.length
                      ? _number(rain[index])
                      : null;
                  return Container(
                    width: 132,
                    margin: const EdgeInsets.only(right: 10),
                    padding: const EdgeInsets.all(14),
                    decoration: BoxDecoration(
                      color: palette.surface.withValues(alpha: .72),
                      borderRadius: BorderRadius.circular(16),
                      border: Border.all(
                        color: palette.border.withValues(alpha: .8),
                      ),
                    ),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(
                          day,
                          style: TextStyle(
                            color: palette.textSecondary,
                            fontSize: 12,
                          ),
                        ),
                        const SizedBox(height: 12),
                        Icon(weather.icon, color: palette.accent, size: 25),
                        const SizedBox(height: 8),
                        Text(
                          weather.label,
                          maxLines: 1,
                          overflow: TextOverflow.ellipsis,
                          style: TextStyle(
                            color: palette.textPrimary,
                            fontSize: 11,
                          ),
                        ),
                        const SizedBox(height: 10),
                        Text(
                          '${high?.round() ?? '—'}°  /  ${low?.round() ?? '—'}°',
                          style: TextStyle(
                            color: palette.textPrimary,
                            fontSize: 13,
                            fontWeight: FontWeight.w700,
                          ),
                        ),
                        if (probability != null) ...[
                          const SizedBox(height: 6),
                          Row(
                            children: [
                              Icon(
                                Icons.water_drop_rounded,
                                color: palette.accent,
                                size: 12,
                              ),
                              const SizedBox(width: 4),
                              Text(
                                '${probability.round()}% rain',
                                style: TextStyle(
                                  color: palette.textSecondary,
                                  fontSize: 10,
                                ),
                              ),
                            ],
                          ),
                        ],
                      ],
                    ),
                  );
                }),
              ),
            ),
    );
  }

  Widget _hourlyCard(
    BuildContext context,
    GalaxyPalette palette,
    Map hourly,
    dynamic currentTime,
  ) {
    final times = hourly['time'] as List? ?? const [];
    final temperatures = hourly['temperature_2m'] as List? ?? const [];
    final codes = hourly['weather_code'] as List? ?? const [];
    final winds = hourly['wind_speed_10m'] as List? ?? const [];
    final rain = hourly['precipitation_probability'] as List? ?? const [];
    var start = 0;
    if (currentTime is String) {
      final nextHour = times.indexWhere(
        (value) => '$value'.compareTo(currentTime) >= 0,
      );
      start = nextHour < 0 ? times.length : nextHour;
    }
    final count = math.min(16, times.length - start).toInt();
    if (count == 0) {
      return _card(
        context,
        palette,
        title: 'Hourly forecast',
        icon: Icons.schedule_rounded,
        child: Text(
          'Hourly forecast is unavailable.',
          style: TextStyle(color: palette.textSecondary),
        ),
      );
    }
    final values = List<double?>.generate(
      count,
      (index) => start + index < temperatures.length
          ? _number(temperatures[start + index])
          : null,
    );
    return _card(
      context,
      palette,
      title: 'Next hours',
      icon: Icons.schedule_rounded,
      child: Scrollbar(
        controller: _hourlyScrollController,
        thumbVisibility: true,
        trackVisibility: true,
        interactive: true,
        thickness: 7,
        radius: const Radius.circular(8),
        child: SingleChildScrollView(
          controller: _hourlyScrollController,
          scrollDirection: Axis.horizontal,
          child: SizedBox(
            width: count * 78.0,
            height: 198,
            child: Column(
              children: [
              SizedBox(
                height: 64,
                width: double.infinity,
                child: CustomPaint(
                  painter: _HourlyTrendPainter(
                    values: values,
                    accent: palette.accent,
                    secondary: palette.accentSecondary,
                    grid: palette.border,
                  ),
                ),
              ),
              Expanded(
                child: Row(
                  children: List.generate(count, (index) {
                    final dataIndex = start + index;
                    final time = DateTime.tryParse('${times[dataIndex]}');
                    final hour = index == 0
                        ? 'Now'
                        : time == null
                        ? '—'
                        : '${time.hour % 12 == 0 ? 12 : time.hour % 12}${time.hour < 12 ? 'a' : 'p'}';
                    final condition = _condition(
                      dataIndex < codes.length
                          ? (codes[dataIndex] as num?)?.toInt()
                          : null,
                      time == null || time.hour >= 6 && time.hour < 18,
                    );
                    final temperature = dataIndex < temperatures.length
                        ? _number(temperatures[dataIndex])
                        : null;
                    final wind = dataIndex < winds.length
                        ? _number(winds[dataIndex])
                        : null;
                    final chance = dataIndex < rain.length
                        ? _number(rain[dataIndex])
                        : null;
                    return SizedBox(
                      width: 78,
                      child: Column(
                        children: [
                          Text(
                            hour,
                            style: TextStyle(
                              color: palette.textSecondary,
                              fontSize: 11,
                            ),
                          ),
                          const SizedBox(height: 7),
                          Icon(
                            condition.icon,
                            color: palette.accentSecondary,
                            size: 20,
                          ),
                          const SizedBox(height: 5),
                          Text(
                            temperature == null
                                ? '—°'
                                : '${temperature.round()}°',
                            style: TextStyle(
                              color: palette.textPrimary,
                              fontWeight: FontWeight.w700,
                              fontSize: 13,
                            ),
                          ),
                          const SizedBox(height: 4),
                          Text(
                            chance != null
                                ? '${chance.round()}% rain'
                                : wind == null
                                ? ' '
                                : '${wind.round()} km/h',
                            maxLines: 1,
                            overflow: TextOverflow.ellipsis,
                            style: TextStyle(
                              color: palette.textSecondary,
                              fontSize: 9,
                            ),
                          ),
                        ],
                      ),
                    );
                  }),
                ),
              ),
              ],
            ),
          ),
        ),
      ),
    );
  }

  Widget _detailsCard(
    BuildContext context,
    GalaxyPalette palette,
    Map current,
    Map air,
    double? aqi,
  ) {
    final values = <(String, String, IconData, Color)>[
      (
        'Feels like',
        _withUnit(current['apparent_temperature'], '°C'),
        Icons.thermostat_rounded,
        const Color(0xFFFB923C),
      ),
      (
        'Wind',
        _withUnit(current['wind_speed_10m'], ' km/h'),
        Icons.air_rounded,
        const Color(0xFF38BDF8),
      ),
      (
        'Humidity',
        _withUnit(current['relative_humidity_2m'], '%'),
        Icons.water_drop_outlined,
        const Color(0xFF60A5FA),
      ),
      (
        'Precipitation',
        _withUnit(current['precipitation'], ' mm'),
        Icons.grain_rounded,
        const Color(0xFF2DD4BF),
      ),
      (
        'Wind direction',
        _direction(current['wind_direction_10m']),
        Icons.explore_rounded,
        const Color(0xFF818CF8),
      ),
      (
        'UV index',
        _withUnit(current['uv_index'], ''),
        Icons.wb_sunny_rounded,
        const Color(0xFFFBBF24),
      ),
      (
        'Visibility',
        current['visibility'] is num
            ? '${((_number(current['visibility']) ?? 0) / 1000).toStringAsFixed(1)} km'
            : '—',
        Icons.visibility_rounded,
        const Color(0xFF67E8F9),
      ),
      (
        'Pressure',
        _withUnit(current['pressure_msl'], ' hPa'),
        Icons.speed_rounded,
        const Color(0xFFFB7185),
      ),
    ];
    return _card(
      context,
      palette,
      title: 'Weather details',
      icon: Icons.tune_rounded,
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          LayoutBuilder(
            builder: (context, constraints) {
              final columns = constraints.maxWidth >= 600
                  ? 4
                  : constraints.maxWidth >= 360
                  ? 2
                  : 1;
              final width =
                  (constraints.maxWidth - 12 * (columns - 1)) / columns;
              return Wrap(
                spacing: 12,
                runSpacing: 12,
                children: values
                    .map(
                      (item) => SizedBox(
                        width: width,
                        child: _metricTile(
                          palette,
                          item.$1,
                          item.$2,
                          item.$3,
                          item.$4,
                        ),
                      ),
                    )
                    .toList(),
              );
            },
          ),
          const SizedBox(height: 18),
          Row(
            children: [
              Icon(Icons.air_rounded, color: _aqiColor(aqi), size: 25),
              const SizedBox(width: 9),
              Text(
                'Air quality',
                style: TextStyle(
                  color: palette.textPrimary,
                  fontSize: 15,
                  fontWeight: FontWeight.w600,
                ),
              ),
              const Spacer(),
              Text(
                aqi == null
                    ? 'Unavailable'
                    : '${aqi.round()} · ${_aqiLabel(aqi)}',
                style: TextStyle(
                  color: _aqiColor(aqi),
                  fontWeight: FontWeight.w700,
                ),
              ),
            ],
          ),
          const SizedBox(height: 12),
          LayoutBuilder(
            builder: (context, constraints) => SizedBox(
              height: 12,
              child: Stack(
                alignment: Alignment.centerLeft,
                children: [
                  Container(
                    height: 8,
                    decoration: BoxDecoration(
                      borderRadius: BorderRadius.circular(6),
                      gradient: const LinearGradient(
                        colors: [
                          Color(0xFF4ADE80),
                          Color(0xFFFACC15),
                          Color(0xFFFB923C),
                          Color(0xFFF87171),
                          Color(0xFFB44B9B),
                        ],
                      ),
                    ),
                  ),
                  if (aqi != null)
                    Positioned(
                      left:
                          (aqi / 300).clamp(0.0, 1.0) *
                          (constraints.maxWidth - 4),
                      child: Container(
                        width: 4,
                        height: 12,
                        decoration: BoxDecoration(
                          color: palette.textPrimary,
                          borderRadius: BorderRadius.circular(3),
                          boxShadow: [
                            BoxShadow(
                              color: palette.background.withValues(alpha: .85),
                              blurRadius: 4,
                            ),
                          ],
                        ),
                      ),
                    ),
                ],
              ),
            ),
          ),
          const SizedBox(height: 12),
          LayoutBuilder(
            builder: (context, constraints) {
              final pollutants = <(String, double?)>[
                ('PM2.5', _number(air['pm2_5'])),
                ('PM10', _number(air['pm10'])),
                ('NO₂', _number(air['nitrogen_dioxide'])),
                ('Ozone', _number(air['ozone'])),
              ];
              final columns = constraints.maxWidth > 580 ? 4 : 2;
              final width =
                  (constraints.maxWidth - 12 * (columns - 1)) / columns;
              return Wrap(
                spacing: 12,
                runSpacing: 10,
                children: pollutants
                    .map(
                      (p) => SizedBox(
                        width: width,
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Text(
                              p.$1,
                              style: TextStyle(
                                color: palette.textSecondary,
                                fontSize: 11,
                              ),
                            ),
                            const SizedBox(height: 3),
                            Text(
                              p.$2 == null ? '—' : p.$2!.toStringAsFixed(1),
                              style: TextStyle(
                                color: palette.textPrimary,
                                fontSize: 16,
                                fontWeight: FontWeight.w700,
                              ),
                            ),
                          ],
                        ),
                      ),
                    )
                    .toList(),
              );
            },
          ),
        ],
      ),
    );
  }

  Widget _metricTile(
    GalaxyPalette palette,
    String label,
    String value,
    IconData icon,
    Color accent,
  ) => Container(
    padding: const EdgeInsets.all(14),
    decoration: BoxDecoration(
      color: palette.surface.withValues(alpha: .72),
      borderRadius: BorderRadius.circular(15),
      border: Border.all(color: palette.border),
    ),
    child: Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Icon(icon, color: accent, size: 21),
        const SizedBox(height: 9),
        Text(
          label,
          style: TextStyle(color: palette.textSecondary, fontSize: 11),
        ),
        const SizedBox(height: 4),
        Text(
          value,
          maxLines: 1,
          overflow: TextOverflow.ellipsis,
          style: TextStyle(
            color: palette.textPrimary,
            fontSize: 16,
            fontWeight: FontWeight.w700,
          ),
        ),
      ],
    ),
  );

  Widget _sunCard(BuildContext context, GalaxyPalette palette, Map daily) {
    final sunrise = _clock(_first(daily['sunrise']));
    final sunset = _clock(_first(daily['sunset']));
    return _card(
      context,
      palette,
      title: 'Sunrise & sunset',
      icon: Icons.wb_twilight_rounded,
      child: SizedBox(
        height: 130,
        child: Column(
          children: [
            Expanded(
              child: CustomPaint(
                size: Size.infinite,
                painter: _SunArcPainter(
                  color: palette.accent.withValues(alpha: .55),
                  track: palette.border,
                ),
              ),
            ),
            Row(
              mainAxisAlignment: MainAxisAlignment.spaceBetween,
              children: [
                _sunTime(palette, Icons.wb_sunny_outlined, sunrise, 'Sunrise'),
                _sunTime(palette, Icons.wb_sunny_rounded, sunset, 'Sunset'),
              ],
            ),
          ],
        ),
      ),
    );
  }

  Widget _sunTime(
    GalaxyPalette palette,
    IconData icon,
    String time,
    String label,
  ) => Row(
    mainAxisSize: MainAxisSize.min,
    children: [
      Icon(icon, size: 18, color: const Color(0xFFFBBF24)),
      const SizedBox(width: 7),
      Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            time,
            style: TextStyle(
              color: palette.textPrimary,
              fontWeight: FontWeight.w700,
            ),
          ),
          Text(
            label,
            style: TextStyle(color: palette.textSecondary, fontSize: 10),
          ),
        ],
      ),
    ],
  );

  Widget _card(
    BuildContext context,
    GalaxyPalette palette, {
    required String title,
    required IconData icon,
    required Widget child,
  }) => Container(
    width: double.infinity,
    padding: const EdgeInsets.all(18),
    decoration: BoxDecoration(
      color: palette.panel.withValues(alpha: .94),
      borderRadius: BorderRadius.circular(20),
      border: Border.all(color: palette.border),
    ),
    child: Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Row(
          children: [
            Icon(icon, size: 18, color: palette.accent),
            const SizedBox(width: 9),
            Text(
              title,
              style: TextStyle(
                color: palette.textPrimary,
                fontSize: 15,
                fontWeight: FontWeight.w600,
              ),
            ),
          ],
        ),
        const SizedBox(height: 16),
        child,
      ],
    ),
  );

  Widget _emptyState(BuildContext context, GalaxyPalette palette) => _card(
    context,
    palette,
    title: 'Choose a location',
    icon: Icons.explore_rounded,
    child: Text(
      'Search for a city above to load live conditions, a short forecast and air quality.',
      style: TextStyle(color: palette.textSecondary, height: 1.5),
    ),
  );

  Widget _errorState(
    BuildContext context,
    GalaxyPalette palette,
    String message,
  ) => _card(
    context,
    palette,
    title: 'Weather unavailable',
    icon: Icons.cloud_off_rounded,
    child: Row(
      children: [
        Expanded(
          child: Text(
            message.replaceAll('_', ' '),
            style: TextStyle(color: palette.textSecondary),
          ),
        ),
        TextButton.icon(
          onPressed: _loadWeather,
          icon: const Icon(Icons.refresh_rounded),
          label: const Text('Retry'),
        ),
      ],
    ),
  );

  double? _number(dynamic value) =>
      value is num ? value.toDouble() : double.tryParse('$value');
  double? _first(dynamic values) =>
      values is List && values.isNotEmpty ? _number(values.first) : null;
  String _withUnit(dynamic value, String unit) => value is num
      ? '${value.toStringAsFixed(value is int ? 0 : 1)}$unit'
      : '—';
  String _clock(dynamic value) {
    final date = DateTime.tryParse('$value');
    if (date == null) return '—';
    final h = date.hour % 12 == 0 ? 12 : date.hour % 12;
    return '$h:${date.minute.toString().padLeft(2, '0')} ${date.hour < 12 ? 'AM' : 'PM'}';
  }

  String _weekday(int day) =>
      const ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'][day - 1];
  String _direction(dynamic value) {
    final degrees = _number(value);
    if (degrees == null) return '—';
    const points = [
      'N',
      'NNE',
      'NE',
      'ENE',
      'E',
      'ESE',
      'SE',
      'SSE',
      'S',
      'SSW',
      'SW',
      'WSW',
      'W',
      'WNW',
      'NW',
      'NNW',
    ];
    return points[(degrees / 22.5).round() % points.length];
  }

  Color _aqiColor(double? aqi) => aqi == null
      ? const Color(0xFF94A3B8)
      : aqi <= 50
      ? const Color(0xFF4ADE80)
      : aqi <= 100
      ? const Color(0xFFFACC15)
      : aqi <= 150
      ? const Color(0xFFFB923C)
      : const Color(0xFFF87171);
  String _aqiLabel(double aqi) => aqi <= 50
      ? 'Good'
      : aqi <= 100
      ? 'Moderate'
      : aqi <= 150
      ? 'Sensitive groups'
      : aqi <= 200
      ? 'Unhealthy'
      : 'Very unhealthy';

  ({String label, IconData icon}) _condition(int? code, bool isDay) {
    if (code == null) return (label: 'Conditions', icon: Icons.cloud_rounded);
    if (code == 0)
      return (
        label: 'Clear',
        icon: isDay ? Icons.wb_sunny_rounded : Icons.nightlight_round,
      );
    if (code == 1 || code == 2)
      return (
        label: 'Mostly clear',
        icon: isDay ? Icons.wb_cloudy_rounded : Icons.nights_stay_rounded,
      );
    if (code == 3) return (label: 'Overcast', icon: Icons.cloud_rounded);
    if (code == 45 || code == 48) return (label: 'Fog', icon: Icons.foggy);
    if (code >= 51 && code <= 67 || code >= 80 && code <= 82)
      return (label: 'Rain', icon: Icons.cloudy_snowing);
    if (code >= 71 && code <= 77 || code >= 85 && code <= 86)
      return (label: 'Snow', icon: Icons.ac_unit_rounded);
    if (code >= 95)
      return (label: 'Thunderstorm', icon: Icons.thunderstorm_rounded);
    return (label: 'Cloudy', icon: Icons.cloud_rounded);
  }
}

class _HourlyTrendPainter extends CustomPainter {
  final List<double?> values;
  final Color accent;
  final Color secondary;
  final Color grid;

  const _HourlyTrendPainter({
    required this.values,
    required this.accent,
    required this.secondary,
    required this.grid,
  });

  @override
  void paint(Canvas canvas, Size size) {
    final valid = values.whereType<double>().toList();
    if (valid.isEmpty) return;
    final minValue = valid.reduce((a, b) => a < b ? a : b) - 1;
    final maxValue = valid.reduce((a, b) => a > b ? a : b) + 1;
    final span = math.max(1.0, maxValue - minValue).toDouble();
    final path = Path();
    final points = <Offset>[];
    for (var i = 0; i < values.length; i++) {
      final value = values[i];
      if (value == null) continue;
      final x = values.length <= 1
          ? size.width / 2
          : size.width * i / (values.length - 1);
      final y =
          size.height - 10 - ((value - minValue) / span) * (size.height - 20);
      final point = Offset(x, y);
      if (points.isEmpty) {
        path.moveTo(point.dx, point.dy);
      } else {
        path.lineTo(point.dx, point.dy);
      }
      points.add(point);
    }
    final linePaint = Paint()
      ..shader = LinearGradient(colors: [secondary, accent])
          .createShader(Offset.zero & size)
      ..style = PaintingStyle.stroke
      ..strokeWidth = 2.5
      ..strokeCap = StrokeCap.round
      ..strokeJoin = StrokeJoin.round;
    final gridPaint = Paint()
      ..color = grid.withValues(alpha: .55)
      ..strokeWidth = 1;
    canvas.drawLine(
      Offset(0, size.height - 3),
      Offset(size.width, size.height - 3),
      gridPaint,
    );
    canvas.drawPath(path, linePaint);
    final dotPaint = Paint()..color = accent;
    final centerPaint = Paint()..color = grid;
    for (final point in points) {
      canvas.drawCircle(point, 4, dotPaint);
      canvas.drawCircle(point, 1.7, centerPaint);
    }
  }

  @override
  bool shouldRepaint(covariant _HourlyTrendPainter oldDelegate) =>
      values != oldDelegate.values ||
      accent != oldDelegate.accent ||
      secondary != oldDelegate.secondary ||
      grid != oldDelegate.grid;
}

class _SunArcPainter extends CustomPainter {
  final Color color;
  final Color track;
  const _SunArcPainter({required this.color, required this.track});

  @override
  void paint(Canvas canvas, Size size) {
    final rect = Rect.fromLTWH(
      8,
      12,
      math.max(0.0, size.width - 16),
      size.height * 2.05,
    );
    final trackPaint = Paint()
      ..color = track.withValues(alpha: .8)
      ..style = PaintingStyle.stroke
      ..strokeWidth = 2.5;
    final arcPaint = Paint()
      ..shader = LinearGradient(colors: [color, const Color(0xFFFBBF24)])
          .createShader(rect)
      ..style = PaintingStyle.stroke
      ..strokeWidth = 3.5
      ..strokeCap = StrokeCap.round;
    canvas.drawArc(rect, math.pi, math.pi, false, trackPaint);
    canvas.drawArc(rect, math.pi, math.pi, false, arcPaint);
    final sunX = size.width * .5;
    canvas.drawCircle(
      Offset(sunX, size.height * .79),
      7,
      Paint()..color = const Color(0xFFFBBF24),
    );
  }

  @override
  bool shouldRepaint(covariant _SunArcPainter oldDelegate) =>
      color != oldDelegate.color || track != oldDelegate.track;
}
