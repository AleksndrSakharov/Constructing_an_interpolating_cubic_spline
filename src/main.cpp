#include "solver.hpp"

#include <filesystem>
#include <iostream>
#include <stdexcept>
#include <string>

int main(int argc, char** argv) {
    try {
        if (argc < 3) {
            std::cerr << "Usage: spline_solver <input.json> <output_dir>\n";
            return 1;
        }

        const std::string inputPath = argv[1];
        const std::string outputDir = argv[2];

        std::filesystem::create_directories(outputDir);

        const InputData input = parseInputJson(inputPath);
        const ProjectResult result = runProjectAnalysis(input);

        writeCsvTables(outputDir, result);
        writeResultJson((std::filesystem::path(outputDir) / "result.json").string(), result);

        std::cout << "Completed. Output written to: " << outputDir << "\n";
        std::cout << "Test case n = " << result.testCase.summary.n
                  << ", max|F-S| = " << result.testCase.summary.functionError.value << "\n";
        std::cout << "Main case n = " << result.mainCase.summary.n
                  << ", max|F-S| = " << result.mainCase.summary.functionError.value << "\n";
        std::cout << "Oscillatory case n = " << result.oscillatoryCase.summary.n
                  << ", max|F-S| = " << result.oscillatoryCase.summary.functionError.value << "\n";
        return 0;
    } catch (const std::exception& ex) {
        std::cerr << "Error: " << ex.what() << "\n";
        return 2;
    }
}
