#pragma once

#include <string>
#include <vector>

struct InputData {
    int testSegments = 4;
    int baseSegments = 16;
    int controlMultiplier = 20;
    double tolerance = 1e-6;
    std::vector<int> convergenceSegments{8, 16, 32, 64, 128, 256};
    int searchStartSegments = 8;
    int searchMultiplier = 2;
    int searchMaxSegments = 4096;
    bool includeSecondDerivative = true;
};

struct SplineCoefficientRow {
    int i = 0;
    double xLeft = 0.0;
    double xRight = 0.0;
    double a = 0.0;
    double b = 0.0;
    double c = 0.0;
    double d = 0.0;
};

struct ComparisonRow {
    int j = 0;
    double x = 0.0;
    double f = 0.0;
    double s = 0.0;
    double diff = 0.0;
    double fPrime = 0.0;
    double sPrime = 0.0;
    double diffPrime = 0.0;
    double fSecond = 0.0;
    double sSecond = 0.0;
    double diffSecond = 0.0;
};

struct ErrorMetric {
    double value = 0.0;
    double x = 0.0;
};

struct AnalysisSummary {
    int n = 0;
    int controlN = 0;
    ErrorMetric functionError;
    ErrorMetric firstDerivativeError;
    ErrorMetric secondDerivativeError;
    bool meetsTolerance = false;
};

struct CaseResult {
    std::string caseId;
    std::string title;
    std::string formula;
    std::string boundaryDescription;
    bool includeSecondDerivative = true;
    std::vector<SplineCoefficientRow> coefficientRows;
    std::vector<ComparisonRow> comparisonRows;
    AnalysisSummary summary;
};

struct ConvergenceRow {
    int n = 0;
    int controlN = 0;
    double functionError = 0.0;
    double firstDerivativeError = 0.0;
    double secondDerivativeError = 0.0;
};

struct ConvergenceStudy {
    std::string caseId;
    std::string title;
    bool includeSecondDerivative = true;
    std::vector<ConvergenceRow> rows;
    double functionOrder = 0.0;
    double firstDerivativeOrder = 0.0;
    double secondDerivativeOrder = 0.0;
    int stagnationN = 0;
};

struct SearchResult {
    bool found = false;
    int requestedToleranceSegments = 0;
    CaseResult analysis;
};

struct ProjectResult {
    InputData input;
    CaseResult testCase;
    CaseResult mainCase;
    CaseResult oscillatoryCase;
    SearchResult toleranceMain;
    SearchResult toleranceOscillatory;
    ConvergenceStudy convergenceMain;
    ConvergenceStudy convergenceOscillatory;
};
