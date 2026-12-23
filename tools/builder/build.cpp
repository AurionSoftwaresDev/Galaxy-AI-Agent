# include "buildConfigurations.h"
# include "executeScript.h"

# include "../helper.h"

# include <iostream>
# include <filesystem>
# include <string>
# include <vector>

using namespace buildPaths;
using namespace buildFileName;
using namespace colors;
using namespace FLAGS;
using namespace helpers;

using namespace std;

int main(int argc, char** argv) {

    configure_terminal_encoding();

    bool user_server_flag           =   false   ;
    bool user_agent_frontend_flag   =   false   ;
    bool output_flag_seen           =   false   ;

    string server_output_directory              ;

    vector<string> given_flags      =   {   }   ;

    for (int index = 1; index < argc; index++) {

        string extracted_flag = argv[index];

        if (extracted_flag == SERVER_FLAG) user_server_flag = true;

        else if (extracted_flag == AGENT_FLAG) user_agent_frontend_flag = true;

        else if (extracted_flag == "-h" || extracted_flag == "--help") {

            print_help_menu();

            return 0;
        }

        else if (extracted_flag == "--output") {

            if (output_flag_seen || index + 1 >= argc) {

                print_error("--output requires one destination path and can be used once.");

                print_help_menu();

                return 2;
            }

            server_output_directory = argv[++index];

            if (server_output_directory.empty() || server_output_directory.rfind("--", 0) == 0) {

                print_error("--output requires a non-empty directory path.");

                print_help_menu();

                return 2;
            }
            
            output_flag_seen = true;
        }

        else if (extracted_flag.rfind("--output=", 0) == 0) {

            if (output_flag_seen || extracted_flag.size() == 9) {

                print_error("--output requires one non-empty destination path and can be used once.");

                print_help_menu();

                return 2;
            }

            server_output_directory = extracted_flag.substr(9);

            output_flag_seen = true;
        }

        else {

            print_error("Invalid flag : " + extracted_flag);

            print_help_menu();

            return 2;
        }

        given_flags.push_back(extracted_flag);
    }

    if (output_flag_seen && !user_server_flag) {

        print_error("--output applies to the server/CLI package; include --server.");

        print_help_menu();

        return 2;
    }

    ExecuteScript executeScript;

    print_banner();

    cout << "\n  " << style("BUILD SELECTION", "\033[1;37m") << "\n";

    if (given_flags.empty()) cout << style("  default : server + desktop", "\033[96m");

    for (string flag : given_flags) cout << "  " << style(flag, "\033[96m");

    cout << endl << flush;

    if (!user_agent_frontend_flag && !user_server_flag) {

        print_step("Preparing both components", "No component flags supplied; server and desktop selected.");

        user_server_flag = true;

        user_agent_frontend_flag = true;
    }

    if (output_flag_seen) {

        namespace fs = std::filesystem;

        fs::path output_path = fs::absolute(fs::path(server_output_directory)).lexically_normal();

        if (fs::exists(output_path) && !fs::is_directory(output_path)) {

            print_error("Output destination exists but is not a directory: " + output_path.string());

            return 2;
        }
        server_output_directory = output_path.string();

        print_step("Custom server destination", server_output_directory);
    }

    if (user_server_flag) {

        print_step("Server and CLI runtime", "Running the backend packaging script.");

        if (!executeScript.runScript(buildPaths::SERVER_FILE_PATH, buildFileName::SERVER_FILE, server_output_directory)) {
            
            return 1;
        }
    }

    if (user_agent_frontend_flag) {

        print_step("Galaxy desktop", "Running the Flutter desktop build script.");

        if (!executeScript.runScript(buildPaths::AGENT_FILE_PATH, buildFileName::AGENT_FILE)) {

            return 1;
        }
    }

    print_success("All selected build steps completed.");
    
    return 0;
}
