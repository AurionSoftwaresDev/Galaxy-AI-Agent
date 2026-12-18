import 'package:flutter/material.dart';

import '../../../../state/assistant_controller.dart';

/// Backend-discovered speech recognition language selector.
class SpeechLanguageCard extends StatelessWidget {
  final AssistantController controller;

  const SpeechLanguageCard({super.key, required this.controller});

  @override
  Widget build(BuildContext context) => AnimatedBuilder(
        animation: controller,
        builder: (context, _) {
          final options = controller.speechLanguages;
          final valid = options.any(
            (option) => option['code']?.toString() == controller.speechLanguage,
          );
          return Container(
            padding: const EdgeInsets.all(14),
            decoration: BoxDecoration(
              color: const Color(0xFF080B12),
              borderRadius: BorderRadius.circular(10),
              border: Border.all(color: const Color(0xFF1E293B)),
            ),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                const Row(children: [
                  Icon(Icons.translate_rounded,
                      size: 17, color: Color(0xFF22D3EE)),
                  SizedBox(width: 8),
                  Text('Speech recognition language',
                      style: TextStyle(
                          fontWeight: FontWeight.w600,
                          color: Color(0xFFF1F5F9))),
                ]),
                const SizedBox(height: 8),
                const Text(
                  'Auto detects the spoken language. Hinglish is the default; English and Hindi can be selected explicitly.',
                  style: TextStyle(fontSize: 11.5, color: Color(0xFF94A3B8)),
                ),
                const SizedBox(height: 10),
                DropdownButtonFormField<String>(
                  value: valid ? controller.speechLanguage : null,
                  isExpanded: true,
                  decoration:
                      const InputDecoration(labelText: 'Recognition language'),
                  items: [
                    for (final option in options)
                      DropdownMenuItem(
                        value: option['code']?.toString(),
                        child: Text(option['name']?.toString() ??
                            option['code'].toString()),
                      ),
                  ],
                  onChanged: (value) {
                    if (value != null) controller.updateSpeechLanguage(value);
                  },
                ),
                if (options.isEmpty)
                  const Padding(
                    padding: EdgeInsets.only(top: 7),
                    child: Text(
                        'Connect to the backend to load supported languages.',
                        style:
                            TextStyle(fontSize: 11, color: Color(0xFFFBBF24))),
                  ),
              ],
            ),
          );
        },
      );
}
