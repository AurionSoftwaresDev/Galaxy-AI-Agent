# pragma once

# include <iostream>

using namespace std;

inline namespace helpers {

    inline void print_help_menu() {

        cout << "Usage : build [--server] [--agent] [--output <directory>]" << endl;
        cout << "Flags : " << endl;
        cout << "\t--server => Build the standalone backend and CLI runtime (3 executables)" << endl;
        cout << "\t--agent => Build the Flutter desktop application" << endl;
        cout << "\t--output <directory> => Set the final destination for the standalone server/CLI package (requires --server)" << endl;
        cout << "\t--output=<directory> => Equivalent form for paths passed as one argument" << endl;
        cout << "\tNo flags => Build both components" << endl;
    }
}
