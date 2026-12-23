# pragma once

# include <iostream>
# include <string>
# include <cstdlib>

# if defined(_WIN32)

#   ifndef NOMINMAX

#     define NOMINMAX

#   endif

#   include <windows.h>

# endif

using namespace std;

inline namespace helpers {

    inline void configure_terminal_encoding() {

        # if defined(_WIN32)

            SetConsoleOutputCP(CP_UTF8);

        # endif
    }

    inline bool terminal_colors_enabled() {

        if (getenv("NO_COLOR") != nullptr) return false;

        # if defined(_WIN32)
        
            return getenv("WT_SESSION") != nullptr || getenv("ANSICON") != nullptr || getenv("TERM") != nullptr;

        # else

            return getenv("TERM") != nullptr && string(getenv("TERM")) != "dumb";

        # endif
    }

    inline string style(const string& value, const string& code) {

        return terminal_colors_enabled() ? code + value + "\033[0m" : value;
    }

    inline void print_banner() {
        
        cout << style("\n  GALAXY  /  UNIFIED BUILDER", "\033[1;96m") << "\n"
             << style("  ──────────────────────────────────────────────────", "\033[90m") << "\n";
    }

    inline void print_step(const string& label, const string& detail) {

        cout << "\n" << style("  ◆  " + label, "\033[1;96m") << "\n"
             << style("     " + detail, "\033[90m") << "\n";
    }

    inline void print_success(const string& message) {

        cout << style("  ✓  " + message, "\033[1;92m") << "\n";
    }
 
    inline void print_error(const string& message) {

        cerr << style("  ✕  " + message, "\033[1;91m") << "\n";
    }

    inline void print_help_menu() {

        print_banner();
        
        cout << "\n  " << style("USAGE", "\033[1;37m") << "\n"
             << "    build [--server] [--agent] [--output <directory>]\n\n"
             << "  "   << style("OPTIONS", "\033[1;37m") << "\n"
             << "    " << style("--server", "\033[1;96m") << "       Build the backend and CLI runtime package\n"
             << "    " << style("--agent", "\033[1;96m") << "        Build the Flutter desktop application\n"
             << "    " << style("--output PATH", "\033[1;96m") << "  Choose server package destination (requires --server)\n"
             << "    " << style("--help", "\033[1;96m") << "         Show this guide\n"
             << "\n  With no component flags, both builds run.\n\n";
    }
}
