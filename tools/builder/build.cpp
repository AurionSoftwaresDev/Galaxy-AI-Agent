# include "buildConfigurations.h"
# include "executeScript.h"
# include "helper.h"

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

                cerr << RED << "[Error] --output requires one destination path and can be used once." << RESET << endl;

                print_help_menu();

                return 2;
            }

            server_output_directory = argv[++index];

            if (server_output_directory.empty() || server_output_directory.rfind("--", 0) == 0) {

                cerr << RED << "[Error] --output requires a non-empty directory path." << RESET << endl;

                print_help_menu();

                return 2;
            }
            
            output_flag_seen = true;
        }

        else if (extracted_flag.rfind("--output=", 0) == 0) {

            if (output_flag_seen || extracted_flag.size() == 9) {

                cerr << RED << "[Error] --output requires one non-empty destination path and can be used once." << RESET << endl;

                print_help_menu();

                return 2;
            }

            server_output_directory = extracted_flag.substr(9);

            output_flag_seen = true;
        }

        else {

            cerr << RED << "[Error] Invalid Flag : " << extracted_flag << RESET << endl;        

            print_help_menu();

            return 2;
        }

        given_flags.push_back(extracted_flag);
    }

    if (output_flag_seen && !user_server_flag) {

        cerr << RED << "[Error] --output applies to the server/CLI package; include --server." << RESET << endl;

        print_help_menu();

        return 2;
    }

    ExecuteScript executeScript;

    cout << "FLAGS USING : ";

    for (string flag : given_flags) cout << flag << ",";

    cout << endl;

    if (!user_agent_frontend_flag && !user_server_flag) {

        cout << "Automatically selecting " << SERVER_FLAG << " and " << AGENT_FLAG << endl;

        cout << "Build Starting..." << endl;

        user_server_flag = true;

        user_agent_frontend_flag = true;
    }

    if (output_flag_seen) {

        namespace fs = std::filesystem;

        fs::path output_path = fs::absolute(fs::path(server_output_directory)).lexically_normal();

        if (fs::exists(output_path) && !fs::is_directory(output_path)) {

            cerr << RED << "[Error] Output destination exists but is not a directory: " << output_path << RESET << endl;

            return 2;
        }
        server_output_directory = output_path.string();

        cout << "Server package destination: " << server_output_directory << endl;
    }

    if (user_server_flag) {

        if (!executeScript.runScript(buildPaths::SERVER_FILE_PATH, buildFileName::SERVER_FILE, server_output_directory)) {
            
            return 1;
        }
    }

    if (user_agent_frontend_flag) {

        if (!executeScript.runScript(buildPaths::AGENT_FILE_PATH, buildFileName::AGENT_FILE)) {

            return 1;
        }
    }

    return 0;
}