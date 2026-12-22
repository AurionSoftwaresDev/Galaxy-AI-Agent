/// Metadata for one PNG saved by the backend image-generation tool.
class GeneratedImage {
    final String id;
    final DateTime createdAt;
    final int sizeBytes;

    const GeneratedImage({
        required this.id,
        required this.createdAt,
        required this.sizeBytes,
    });

    /// Builds the backend URL used by Flutter's image decoder.
    Uri imageUri(String baseUrl) {
        final normalizedBase = baseUrl.endsWith('/')
            ? baseUrl.substring(0, baseUrl.length - 1)
            : baseUrl;
        return Uri.parse('$normalizedBase/generated-images/$id');
    }

    factory GeneratedImage.fromJson(Map<String, dynamic> json) {
        final id = json['id'] as String? ?? '';
        if (!RegExp(r'^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$').hasMatch(id)) {
            throw const FormatException('Generated image has an invalid ID');
        }
        return GeneratedImage(
            id: id,
            createdAt: DateTime.tryParse(json['created_at'] as String? ?? '') ??
                DateTime.fromMillisecondsSinceEpoch(0, isUtc: true),
            sizeBytes: (json['size_bytes'] as num?)?.toInt() ?? 0,
        );
    }
}
