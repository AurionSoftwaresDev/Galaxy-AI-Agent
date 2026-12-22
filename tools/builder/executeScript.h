# pragma once

# include <iostream>
# include <string>
# include <filesystem>
# include <cstdlib>

namespace fs = std::filesystem;

class ExecuteScript {

    private:

        inline auto getOS() -> std::string {

            # if defined(_WIN32)

                return "windows";

            # elif defined(__APPLE__)

                return "darwin";

            # elif defined(__linux__)

                return "linux";

            # else

                return "unknown";

            # endif
        }

    public:

        inline auto runScript(
            const std::string &subFolder,
            const std::string &scriptName,
            const std::string &serverOutputDirectory = ""
        ) -> bool {

            std::string os = getOS();

            fs::path rootPath = fs::current_path().parent_path().parent_path();

            fs::path scriptPath = rootPath / "scripts" / subFolder / scriptName;

            std::cout << "Script Path : " << scriptPath << std::endl;

            std::string command;

            if (os == "windows") {

                scriptPath.replace_extension(".bat");

                command = "\"" + scriptPath.string() + "\"";

            }
            else if (os == "linux" || os == "darwin") {

                scriptPath.replace_extension(".sh");

                command = "bash \"" + scriptPath.string() + "\"";
            }
            else {

                std::cerr << "Error: Unsupported OS type.\n";

                return false;
            }

            std::cout << "Building " << subFolder << " script : " << scriptName << "...\n" << std::flush;

            if (!serverOutputDirectory.empty()) {

                # if defined(_WIN32)

                    if (_putenv_s("GALAXY_BUILD_OUTPUT", serverOutputDirectory.c_str()) != 0) {

                        std::cerr << "Error: Could not pass the server output directory to the build script.\n";

                        return false;
                    }

                # else

                    if (setenv("GALAXY_BUILD_OUTPUT", serverOutputDirectory.c_str(), 1) != 0) {

                        std::cerr << "Error: Could not pass the server output directory to the build script.\n";

                        return false;
                    }

                # endif
            }

            int result = std::system(command.c_str());

            if (result == 0) {

                std::cout << "Successfully Builded!\n\n";

                return true;
            }

            else {

                std::cerr << "Failed with exit code: " << result << "\n\n";

                return false;
            }
        }
};
