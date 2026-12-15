import 'package:flutter/material.dart';

import '../../models/generated_image.dart';

/// Saved image gallery and its zoomable image viewer.
class ChatImageGallery extends StatelessWidget {
    final List<GeneratedImage> images;
    final String imageBaseUrl;
    final Future<void> Function()? onRefreshImages;

    const ChatImageGallery({
        super.key,
        required this.images,
        required this.imageBaseUrl,
        this.onRefreshImages,
    });

    void _showImageViewer(BuildContext context, GeneratedImage image) {
        showDialog<void>(
            context: context,
            builder: (dialogContext) => Dialog(
                backgroundColor: const Color(0xFF080C16),
                insetPadding: const EdgeInsets.all(24),
                child: Stack(
                    children: [
                        InteractiveViewer(
                            minScale: 0.5,
                            maxScale: 5,
                            child: Image.network(
                                image.imageUri(imageBaseUrl).toString(),
                                fit: BoxFit.contain,
                                errorBuilder: (_, __, ___) => const Center(
                                    child: Text('Could not load this image'),
                                ),
                            ),
                        ),
                        Positioned(
                            right: 4,
                            top: 4,
                            child: IconButton(
                                tooltip: 'Close image',
                                onPressed: () => Navigator.pop(dialogContext),
                                icon: const Icon(Icons.close_rounded),
                            ),
                        ),
                    ],
                ),
            ),
        );
    }

    @override
    Widget build(BuildContext context) {
        return Column(
            children: [
                Padding(
                    padding: const EdgeInsets.fromLTRB(14, 12, 8, 8),
                    child: Row(
                        children: [
                            Expanded(
                                child: Text(
                                    '${images.length} saved image${images.length == 1 ? '' : 's'}',
                                    style: const TextStyle(
                                        color: Color(0xFF94A3B8),
                                        fontSize: 11,
                                    ),
                                ),
                            ),
                            IconButton(
                                tooltip: 'Refresh images',
                                onPressed: onRefreshImages,
                                icon: const Icon(
                                    Icons.refresh_rounded,
                                    size: 18,
                                    color: Color(0xFF22D3EE),
                                ),
                            ),
                        ],
                    ),
                ),
                Expanded(
                    child: images.isEmpty
                        ? const Center(
                            child: Column(
                                mainAxisSize: MainAxisSize.min,
                                children: [
                                    Icon(
                                        Icons.photo_library_outlined,
                                        size: 36,
                                        color: Color(0xFF475569),
                                    ),
                                    SizedBox(height: 10),
                                    Text(
                                        'No generated images yet',
                                        style: TextStyle(
                                            color: Color(0xFF94A3B8),
                                            fontSize: 12,
                                        ),
                                    ),
                                ],
                            ),
                        )
                        : GridView.builder(
                            padding: const EdgeInsets.fromLTRB(12, 4, 12, 16),
                            gridDelegate:
                                const SliverGridDelegateWithFixedCrossAxisCount(
                                    crossAxisCount: 2,
                                    crossAxisSpacing: 9,
                                    mainAxisSpacing: 9,
                                    childAspectRatio: 0.9,
                                ),
                            itemCount: images.length,
                            itemBuilder: (context, index) {
                                final image = images[index];
                                return InkWell(
                                    onTap: () => _showImageViewer(context, image),
                                    borderRadius: BorderRadius.circular(10),
                                    child: ClipRRect(
                                        borderRadius: BorderRadius.circular(10),
                                        child: Container(
                                            decoration: BoxDecoration(
                                                color: const Color(0xFF111827),
                                                border: Border.all(
                                                    color: const Color(0xFF1E293B),
                                                ),
                                                borderRadius: BorderRadius.circular(10),
                                            ),
                                            child: Image.network(
                                                image.imageUri(imageBaseUrl).toString(),
                                                fit: BoxFit.cover,
                                                errorBuilder: (_, __, ___) => const Center(
                                                    child: Icon(
                                                        Icons.broken_image_outlined,
                                                        color: Color(0xFF64748B),
                                                    ),
                                                ),
                                            ),
                                        ),
                                    ),
                                );
                            },
                        ),
                ),
            ],
        );
    }
}
