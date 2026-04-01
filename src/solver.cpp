#include "solver.hpp"

#include <algorithm>
#include <cmath>
#include <cctype>
#include <filesystem>
#include <fstream>
#include <functional>
#include <iomanip>
#include <limits>
#include <numeric>
#include <sstream>
#include <stdexcept>

namespace {

constexpr double kPi = 3.141592653589793238462643383279502884;

enum class FunctionKind {
    TestPiecewise,
    Main,
    Oscillatory
};

struct CaseDefinition {
    std::string caseId;
    std::string title;
    std::string formula;
    std::string boundaryDescription;
    double left = 0.0;
    double right = 0.0;
    double leftSecondBoundary = 0.0;
    double rightSecondBoundary = 0.0;
    std::function<double(double)> value;
    std::function<double(double)> first;
    std::function<double(double)> second;
};

struct SplineSegment {
    double xLeft = 0.0;
    double xRight = 0.0;
    double a = 0.0;
    double b = 0.0;
    double c = 0.0;
    double d = 0.0;
};

struct SplineData {
    std::vector<double> nodes;
    std::vector<SplineSegment> segments;
};

struct EvalPoint {
    double value = 0.0;
    double first = 0.0;
    double second = 0.0;
};

std::string readTextFile(const std::string& path) {
    std::ifstream in(path);
    if (!in) {
        throw std::runtime_error("Cannot open input file: " + path);
    }
    std::ostringstream buffer;
    buffer << in.rdbuf();
    return buffer.str();
}

double parseNumber(const std::string& text, const std::string& key, double fallback) {
    const std::string needle = "\"" + key + "\"";
    size_t pos = text.find(needle);
    if (pos == std::string::npos) {
        return fallback;
    }
    pos = text.find(':', pos);
    if (pos == std::string::npos) {
        return fallback;
    }
    ++pos;
    while (pos < text.size() && std::isspace(static_cast<unsigned char>(text[pos]))) {
        ++pos;
    }

    size_t end = pos;
    while (end < text.size()) {
        const char ch = text[end];
        if (!(std::isdigit(static_cast<unsigned char>(ch)) || ch == '.' || ch == '-' || ch == '+' || ch == 'e' || ch == 'E')) {
            break;
        }
        ++end;
    }

    if (end == pos) {
        return fallback;
    }
    return std::stod(text.substr(pos, end - pos));
}

int parseInt(const std::string& text, const std::string& key, int fallback) {
    return static_cast<int>(std::llround(parseNumber(text, key, static_cast<double>(fallback))));
}

bool parseBool(const std::string& text, const std::string& key, bool fallback) {
    const std::string needle = "\"" + key + "\"";
    size_t pos = text.find(needle);
    if (pos == std::string::npos) {
        return fallback;
    }
    pos = text.find(':', pos);
    if (pos == std::string::npos) {
        return fallback;
    }
    ++pos;
    while (pos < text.size() && std::isspace(static_cast<unsigned char>(text[pos]))) {
        ++pos;
    }
    if (text.compare(pos, 4, "true") == 0) {
        return true;
    }
    if (text.compare(pos, 5, "false") == 0) {
        return false;
    }
    return fallback;
}

std::vector<int> parseIntArray(const std::string& text, const std::string& key, const std::vector<int>& fallback) {
    const std::string needle = "\"" + key + "\"";
    size_t pos = text.find(needle);
    if (pos == std::string::npos) {
        return fallback;
    }
    pos = text.find('[', pos);
    if (pos == std::string::npos) {
        return fallback;
    }
    const size_t end = text.find(']', pos);
    if (end == std::string::npos || end <= pos + 1) {
        return fallback;
    }

    std::vector<int> values;
    std::stringstream ss(text.substr(pos + 1, end - pos - 1));
    std::string token;
    while (std::getline(ss, token, ',')) {
        std::stringstream ts(token);
        int value = 0;
        ts >> value;
        if (!ts.fail()) {
            values.push_back(value);
        }
    }
    return values.empty() ? fallback : values;
}

double mainFunction(double x) {
    return std::sin(x + 1.0) / x;
}

double mainFunctionFirst(double x) {
    return std::cos(x + 1.0) / x - std::sin(x + 1.0) / (x * x);
}

double mainFunctionSecond(double x) {
    return -std::sin(x + 1.0) / x - 2.0 * std::cos(x + 1.0) / (x * x) + 2.0 * std::sin(x + 1.0) / (x * x * x);
}

double testFunction(double x) {
    if (x < 0.0) {
        return x * x * x + 3.0 * x * x;
    }
    return -x * x * x + 3.0 * x * x;
}

double testFunctionFirst(double x) {
    if (x < 0.0) {
        return 3.0 * x * x + 6.0 * x;
    }
    return -3.0 * x * x + 6.0 * x;
}

double testFunctionSecond(double x) {
    if (x < 0.0) {
        return 6.0 * x + 6.0;
    }
    return -6.0 * x + 6.0;
}

CaseDefinition makeCaseDefinition(FunctionKind kind) {
    switch (kind) {
        case FunctionKind::TestPiecewise:
            return CaseDefinition{
                "test",
                "Test function phi(x)",
                "phi(x)",
                "S''(-1) = phi''(-1) = 0, S''(1) = phi''(1) = 0",
                -1.0,
                1.0,
                testFunctionSecond(-1.0),
                testFunctionSecond(1.0),
                testFunction,
                testFunctionFirst,
                testFunctionSecond
            };
        case FunctionKind::Main:
            return CaseDefinition{
                "main",
                "Main function f(x)",
                "sin(x + 1) / x",
                "Natural boundary conditions: S''(1) = 0, S''(pi) = 0",
                1.0,
                kPi,
                0.0,
                0.0,
                mainFunction,
                mainFunctionFirst,
                mainFunctionSecond
            };
        case FunctionKind::Oscillatory:
            return CaseDefinition{
                "oscillatory",
                "Oscillatory function f(x) + cos(10x)",
                "sin(x + 1) / x + cos(10x)",
                "Natural boundary conditions: S''(1) = 0, S''(pi) = 0",
                1.0,
                kPi,
                0.0,
                0.0,
                [](double x) { return mainFunction(x) + std::cos(10.0 * x); },
                [](double x) { return mainFunctionFirst(x) - 10.0 * std::sin(10.0 * x); },
                [](double x) { return mainFunctionSecond(x) - 100.0 * std::cos(10.0 * x); }
            };
    }
    throw std::runtime_error("Unsupported function kind");
}

std::vector<double> buildUniformNodes(double left, double right, int n) {
    std::vector<double> nodes(static_cast<size_t>(n) + 1, 0.0);
    const double h = (right - left) / static_cast<double>(n);
    for (int i = 0; i <= n; ++i) {
        nodes[static_cast<size_t>(i)] = left + h * static_cast<double>(i);
    }
    nodes.back() = right;
    return nodes;
}

std::vector<double> solveTridiagonal(
    const std::vector<double>& lower,
    const std::vector<double>& diagonal,
    const std::vector<double>& upper,
    const std::vector<double>& rhs) {

    const size_t n = diagonal.size();
    if (rhs.size() != n) {
        throw std::runtime_error("Invalid tridiagonal system size");
    }
    if (n == 0) {
        return {};
    }

    std::vector<double> cPrime(n, 0.0);
    std::vector<double> dPrime(n, 0.0);

    if (std::abs(diagonal[0]) < 1e-15) {
        throw std::runtime_error("Degenerate tridiagonal matrix");
    }

    cPrime[0] = n > 1 ? upper[0] / diagonal[0] : 0.0;
    dPrime[0] = rhs[0] / diagonal[0];

    for (size_t i = 1; i < n; ++i) {
        const double denom = diagonal[i] - lower[i - 1] * cPrime[i - 1];
        if (std::abs(denom) < 1e-15) {
            throw std::runtime_error("Degenerate tridiagonal matrix");
        }
        cPrime[i] = (i + 1 < n) ? upper[i] / denom : 0.0;
        dPrime[i] = (rhs[i] - lower[i - 1] * dPrime[i - 1]) / denom;
    }

    std::vector<double> x(n, 0.0);
    x[n - 1] = dPrime[n - 1];
    for (size_t i = n - 1; i-- > 0;) {
        x[i] = dPrime[i] - cPrime[i] * x[i + 1];
    }
    return x;
}

SplineData buildSpline(const CaseDefinition& def, int n) {
    if (n <= 0) {
        throw std::runtime_error("Number of spline segments n must be positive");
    }

    SplineData spline;
    spline.nodes = buildUniformNodes(def.left, def.right, n);

    std::vector<double> values(static_cast<size_t>(n) + 1, 0.0);
    for (int i = 0; i <= n; ++i) {
        values[static_cast<size_t>(i)] = def.value(spline.nodes[static_cast<size_t>(i)]);
    }

    const double h = (def.right - def.left) / static_cast<double>(n);
    std::vector<double> second(static_cast<size_t>(n) + 1, 0.0);
    second.front() = def.leftSecondBoundary;
    second.back() = def.rightSecondBoundary;

    if (n > 1) {
        const int interiorSize = n - 1;
        std::vector<double> lower(static_cast<size_t>(std::max(0, interiorSize - 1)), 1.0);
        std::vector<double> diagonal(static_cast<size_t>(interiorSize), 4.0);
        std::vector<double> upper(static_cast<size_t>(std::max(0, interiorSize - 1)), 1.0);
        std::vector<double> rhs(static_cast<size_t>(interiorSize), 0.0);

        for (int i = 1; i <= n - 1; ++i) {
            rhs[static_cast<size_t>(i - 1)] =
                6.0 * (values[static_cast<size_t>(i + 1)] - 2.0 * values[static_cast<size_t>(i)] +
                       values[static_cast<size_t>(i - 1)]) / (h * h);
        }

        rhs.front() -= second.front();
        rhs.back() -= second.back();

        const std::vector<double> interior = solveTridiagonal(lower, diagonal, upper, rhs);
        for (int i = 1; i <= n - 1; ++i) {
            second[static_cast<size_t>(i)] = interior[static_cast<size_t>(i - 1)];
        }
    }

    spline.segments.reserve(static_cast<size_t>(n));
    for (int i = 1; i <= n; ++i) {
        const double miPrev = second[static_cast<size_t>(i - 1)];
        const double mi = second[static_cast<size_t>(i)];
        const double fiPrev = values[static_cast<size_t>(i - 1)];
        const double fi = values[static_cast<size_t>(i)];

        SplineSegment segment;
        segment.xLeft = spline.nodes[static_cast<size_t>(i - 1)];
        segment.xRight = spline.nodes[static_cast<size_t>(i)];
        segment.a = fi;
        segment.b = (fi - fiPrev) / h + h * (2.0 * mi + miPrev) / 6.0;
        segment.c = mi;
        segment.d = (mi - miPrev) / h;
        spline.segments.push_back(segment);
    }

    return spline;
}

EvalPoint evaluateSpline(const SplineData& spline, double x) {
    if (spline.segments.empty()) {
        throw std::runtime_error("Spline has no segments");
    }

    const std::vector<double>& nodes = spline.nodes;
    const double clampedX = std::clamp(x, nodes.front(), nodes.back());

    const auto upper = std::lower_bound(nodes.begin() + 1, nodes.end(), clampedX);
    size_t index = 0;
    if (upper == nodes.end()) {
        index = spline.segments.size() - 1;
    } else {
        index = static_cast<size_t>(upper - nodes.begin() - 1);
    }

    const SplineSegment& segment = spline.segments[index];
    const double t = clampedX - segment.xRight;
    const double value = segment.a + segment.b * t + segment.c * t * t / 2.0 + segment.d * t * t * t / 6.0;
    const double first = segment.b + segment.c * t + segment.d * t * t / 2.0;
    const double second = segment.c + segment.d * t;
    return {value, first, second};
}

void updateMetric(ErrorMetric& metric, double absError, double x) {
    if (absError > metric.value) {
        metric.value = absError;
        metric.x = x;
    }
}

CaseResult analyzeCase(const CaseDefinition& def, int n, int controlMultiplier, double tolerance, bool includeSecondDerivative) {
    const int safeControlMultiplier = std::max(1, controlMultiplier);
    const int controlN = n * safeControlMultiplier;
    const SplineData spline = buildSpline(def, n);
    const double left = def.left;
    const double right = def.right;
    const double controlH = (right - left) / static_cast<double>(controlN);

    CaseResult result;
    result.caseId = def.caseId;
    result.title = def.title;
    result.formula = def.formula;
    result.boundaryDescription = def.boundaryDescription;
    result.includeSecondDerivative = includeSecondDerivative;
    result.summary.n = n;
    result.summary.controlN = controlN;

    result.coefficientRows.reserve(spline.segments.size());
    for (size_t i = 0; i < spline.segments.size(); ++i) {
        const SplineSegment& segment = spline.segments[i];
        result.coefficientRows.push_back(
            SplineCoefficientRow{
                static_cast<int>(i + 1),
                segment.xLeft,
                segment.xRight,
                segment.a,
                segment.b,
                segment.c,
                segment.d
            });
    }

    result.comparisonRows.reserve(static_cast<size_t>(controlN) + 1);
    for (int j = 0; j <= controlN; ++j) {
        const double x = (j == controlN) ? right : left + static_cast<double>(j) * controlH;
        const EvalPoint splineValue = evaluateSpline(spline, x);
        const double f = def.value(x);
        const double fPrime = def.first(x);
        const double fSecond = def.second(x);
        const double diff = f - splineValue.value;
        const double diffPrime = fPrime - splineValue.first;
        const double diffSecond = fSecond - splineValue.second;

        result.comparisonRows.push_back(
            ComparisonRow{
                j,
                x,
                f,
                splineValue.value,
                diff,
                fPrime,
                splineValue.first,
                diffPrime,
                fSecond,
                splineValue.second,
                diffSecond
            });

        updateMetric(result.summary.functionError, std::abs(diff), x);
        updateMetric(result.summary.firstDerivativeError, std::abs(diffPrime), x);
        updateMetric(result.summary.secondDerivativeError, std::abs(diffSecond), x);
    }

    result.summary.meetsTolerance = result.summary.functionError.value <= tolerance;
    return result;
}

template <typename Getter>
double estimateOrder(const std::vector<ConvergenceRow>& rows, Getter getter) {
    std::vector<double> orders;
    for (size_t i = 1; i < rows.size(); ++i) {
        const double previous = getter(rows[i - 1]);
        const double current = getter(rows[i]);
        if (previous <= 0.0 || current <= 0.0) {
            continue;
        }

        const double ratioN = static_cast<double>(rows[i].n) / static_cast<double>(rows[i - 1].n);
        if (ratioN <= 1.0) {
            continue;
        }
        orders.push_back(std::log(previous / current) / std::log(ratioN));
    }

    if (orders.empty()) {
        return 0.0;
    }
    return std::accumulate(orders.begin(), orders.end(), 0.0) / static_cast<double>(orders.size());
}

int detectStagnation(const std::vector<ConvergenceRow>& rows) {
    for (size_t i = 1; i < rows.size(); ++i) {
        if (rows[i].functionError >= rows[i - 1].functionError) {
            return rows[i].n;
        }
    }
    return 0;
}

ConvergenceStudy buildConvergenceStudy(
    const CaseDefinition& def,
    const std::vector<int>& convergenceSegments,
    int controlMultiplier,
    bool includeSecondDerivative) {

    ConvergenceStudy study;
    study.caseId = def.caseId;
    study.title = def.title;
    study.includeSecondDerivative = includeSecondDerivative;
    study.rows.reserve(convergenceSegments.size());

    for (int n : convergenceSegments) {
        const CaseResult analysis = analyzeCase(def, n, controlMultiplier, 0.0, includeSecondDerivative);
        study.rows.push_back(
            ConvergenceRow{
                analysis.summary.n,
                analysis.summary.controlN,
                analysis.summary.functionError.value,
                analysis.summary.firstDerivativeError.value,
                analysis.summary.secondDerivativeError.value
            });
    }

    study.functionOrder = estimateOrder(study.rows, [](const ConvergenceRow& row) { return row.functionError; });
    study.firstDerivativeOrder = estimateOrder(study.rows, [](const ConvergenceRow& row) { return row.firstDerivativeError; });
    study.secondDerivativeOrder = estimateOrder(study.rows, [](const ConvergenceRow& row) { return row.secondDerivativeError; });
    study.stagnationN = detectStagnation(study.rows);
    return study;
}

SearchResult findToleranceCase(
    const CaseDefinition& def,
    int startN,
    int multiplier,
    int maxN,
    int controlMultiplier,
    double tolerance,
    bool includeSecondDerivative) {

    SearchResult result;
    int n = startN;
    CaseResult latest = analyzeCase(def, n, controlMultiplier, tolerance, includeSecondDerivative);

    while (n <= maxN) {
        latest = analyzeCase(def, n, controlMultiplier, tolerance, includeSecondDerivative);
        if (latest.summary.meetsTolerance) {
            result.found = true;
            result.requestedToleranceSegments = n;
            result.analysis = latest;
            return result;
        }

        if (n > maxN / multiplier) {
            break;
        }
        n *= multiplier;
    }

    result.found = false;
    result.requestedToleranceSegments = latest.summary.n;
    result.analysis = latest;
    return result;
}

std::string escapeJson(const std::string& text) {
    std::string out;
    out.reserve(text.size());
    for (char ch : text) {
        switch (ch) {
            case '\\':
                out += "\\\\";
                break;
            case '"':
                out += "\\\"";
                break;
            case '\n':
                out += "\\n";
                break;
            case '\r':
                out += "\\r";
                break;
            case '\t':
                out += "\\t";
                break;
            default:
                out += ch;
                break;
        }
    }
    return out;
}

void writeErrorMetricJson(std::ostream& out, const ErrorMetric& metric) {
    out << "{\"value\":" << std::setprecision(16) << metric.value
        << ",\"x\":" << metric.x << "}";
}

void writeCaseJson(std::ostream& out, const CaseResult& result) {
    out << "{\n";
    out << "\"caseId\":\"" << escapeJson(result.caseId) << "\",\n";
    out << "\"title\":\"" << escapeJson(result.title) << "\",\n";
    out << "\"formula\":\"" << escapeJson(result.formula) << "\",\n";
    out << "\"boundaryDescription\":\"" << escapeJson(result.boundaryDescription) << "\",\n";
    out << "\"includeSecondDerivative\":" << (result.includeSecondDerivative ? "true" : "false") << ",\n";
    out << "\"summary\":{";
    out << "\"n\":" << result.summary.n << ",";
    out << "\"controlN\":" << result.summary.controlN << ",";
    out << "\"functionError\":";
    writeErrorMetricJson(out, result.summary.functionError);
    out << ",";
    out << "\"firstDerivativeError\":";
    writeErrorMetricJson(out, result.summary.firstDerivativeError);
    out << ",";
    out << "\"secondDerivativeError\":";
    writeErrorMetricJson(out, result.summary.secondDerivativeError);
    out << ",";
    out << "\"meetsTolerance\":" << (result.summary.meetsTolerance ? "true" : "false");
    out << "},\n";

    out << "\"coefficientRows\":[\n";
    for (size_t i = 0; i < result.coefficientRows.size(); ++i) {
        const SplineCoefficientRow& row = result.coefficientRows[i];
        out << "{"
            << "\"i\":" << row.i << ","
            << "\"xLeft\":" << std::setprecision(16) << row.xLeft << ","
            << "\"xRight\":" << row.xRight << ","
            << "\"a\":" << row.a << ","
            << "\"b\":" << row.b << ","
            << "\"c\":" << row.c << ","
            << "\"d\":" << row.d
            << "}";
        if (i + 1 < result.coefficientRows.size()) {
            out << ",";
        }
        out << "\n";
    }
    out << "],\n";

    out << "\"comparisonRows\":[\n";
    for (size_t i = 0; i < result.comparisonRows.size(); ++i) {
        const ComparisonRow& row = result.comparisonRows[i];
        out << "{"
            << "\"j\":" << row.j << ","
            << "\"x\":" << std::setprecision(16) << row.x << ","
            << "\"f\":" << row.f << ","
            << "\"s\":" << row.s << ","
            << "\"diff\":" << row.diff << ","
            << "\"fPrime\":" << row.fPrime << ","
            << "\"sPrime\":" << row.sPrime << ","
            << "\"diffPrime\":" << row.diffPrime << ","
            << "\"fSecond\":" << row.fSecond << ","
            << "\"sSecond\":" << row.sSecond << ","
            << "\"diffSecond\":" << row.diffSecond
            << "}";
        if (i + 1 < result.comparisonRows.size()) {
            out << ",";
        }
        out << "\n";
    }
    out << "]\n";
    out << "}";
}

void writeConvergenceJson(std::ostream& out, const ConvergenceStudy& study) {
    out << "{\n";
    out << "\"caseId\":\"" << escapeJson(study.caseId) << "\",\n";
    out << "\"title\":\"" << escapeJson(study.title) << "\",\n";
    out << "\"includeSecondDerivative\":" << (study.includeSecondDerivative ? "true" : "false") << ",\n";
    out << "\"functionOrder\":" << std::setprecision(16) << study.functionOrder << ",\n";
    out << "\"firstDerivativeOrder\":" << study.firstDerivativeOrder << ",\n";
    out << "\"secondDerivativeOrder\":" << study.secondDerivativeOrder << ",\n";
    out << "\"stagnationN\":" << study.stagnationN << ",\n";
    out << "\"rows\":[\n";
    for (size_t i = 0; i < study.rows.size(); ++i) {
        const ConvergenceRow& row = study.rows[i];
        out << "{"
            << "\"n\":" << row.n << ","
            << "\"controlN\":" << row.controlN << ","
            << "\"functionError\":" << std::setprecision(16) << row.functionError << ","
            << "\"firstDerivativeError\":" << row.firstDerivativeError << ","
            << "\"secondDerivativeError\":" << row.secondDerivativeError
            << "}";
        if (i + 1 < study.rows.size()) {
            out << ",";
        }
        out << "\n";
    }
    out << "]\n";
    out << "}";
}

void writeSearchJson(std::ostream& out, const SearchResult& result) {
    out << "{\n";
    out << "\"found\":" << (result.found ? "true" : "false") << ",\n";
    out << "\"requestedToleranceSegments\":" << result.requestedToleranceSegments << ",\n";
    out << "\"analysis\":";
    writeCaseJson(out, result.analysis);
    out << "\n}";
}

void writeCaseCoefficientCsv(const std::filesystem::path& path, const CaseResult& result) {
    std::ofstream out(path);
    if (!out) {
        throw std::runtime_error("Cannot write file: " + path.string());
    }
    out << "i,x_{i-1},x_i,a_i,b_i,c_i,d_i\n";
    out << std::setprecision(12);
    for (const SplineCoefficientRow& row : result.coefficientRows) {
        out << row.i << ","
            << row.xLeft << ","
            << row.xRight << ","
            << row.a << ","
            << row.b << ","
            << row.c << ","
            << row.d << "\n";
    }
}

void writeCaseComparisonCsv(const std::filesystem::path& path, const CaseResult& result) {
    std::ofstream out(path);
    if (!out) {
        throw std::runtime_error("Cannot write file: " + path.string());
    }
    out << "j,x_j,F(x_j),S(x_j),F_minus_S,F'(x_j),S'(x_j),F'_minus_S',F''(x_j),S''(x_j),F''_minus_S''\n";
    out << std::setprecision(12);
    for (const ComparisonRow& row : result.comparisonRows) {
        out << row.j << ","
            << row.x << ","
            << row.f << ","
            << row.s << ","
            << row.diff << ","
            << row.fPrime << ","
            << row.sPrime << ","
            << row.diffPrime << ","
            << row.fSecond << ","
            << row.sSecond << ","
            << row.diffSecond << "\n";
    }
}

void writeCaseSecondDerivativeCsv(const std::filesystem::path& path, const CaseResult& result) {
    std::ofstream out(path);
    if (!out) {
        throw std::runtime_error("Cannot write file: " + path.string());
    }
    out << "j,x_j,F''(x_j),S''(x_j),F''_minus_S''\n";
    out << std::setprecision(12);
    for (const ComparisonRow& row : result.comparisonRows) {
        out << row.j << ","
            << row.x << ","
            << row.fSecond << ","
            << row.sSecond << ","
            << row.diffSecond << "\n";
    }
}

void writeConvergenceCsv(const std::filesystem::path& path, const ConvergenceStudy& study) {
    std::ofstream out(path);
    if (!out) {
        throw std::runtime_error("Cannot write file: " + path.string());
    }
    out << "n,controlN,max_abs_F_minus_S,max_abs_F'_minus_S',max_abs_F''_minus_S''\n";
    out << std::setprecision(12);
    for (const ConvergenceRow& row : study.rows) {
        out << row.n << ","
            << row.controlN << ","
            << row.functionError << ","
            << row.firstDerivativeError << ","
            << row.secondDerivativeError << "\n";
    }
}

void writeOverviewCsv(const std::filesystem::path& path, const ProjectResult& result) {
    std::ofstream out(path);
    if (!out) {
        throw std::runtime_error("Cannot write file: " + path.string());
    }

    out << "metric,main,oscillatory,test\n";
    out << std::setprecision(12);
    out << "base_n," << result.mainCase.summary.n << "," << result.oscillatoryCase.summary.n << "," << result.testCase.summary.n << "\n";
    out << "base_max_abs_F_minus_S," << result.mainCase.summary.functionError.value << ","
        << result.oscillatoryCase.summary.functionError.value << ","
        << result.testCase.summary.functionError.value << "\n";
    out << "base_max_abs_F'_minus_S'," << result.mainCase.summary.firstDerivativeError.value << ","
        << result.oscillatoryCase.summary.firstDerivativeError.value << ","
        << result.testCase.summary.firstDerivativeError.value << "\n";
    out << "base_max_abs_F''_minus_S''," << result.mainCase.summary.secondDerivativeError.value << ","
        << result.oscillatoryCase.summary.secondDerivativeError.value << ","
        << result.testCase.summary.secondDerivativeError.value << "\n";
    out << "tolerance_n," << result.toleranceMain.analysis.summary.n << ","
        << result.toleranceOscillatory.analysis.summary.n << ","
        << result.testCase.summary.n << "\n";
    out << "tolerance_max_abs_F_minus_S," << result.toleranceMain.analysis.summary.functionError.value << ","
        << result.toleranceOscillatory.analysis.summary.functionError.value << ","
        << result.testCase.summary.functionError.value << "\n";
    out << "tolerance_max_abs_F'_minus_S'," << result.toleranceMain.analysis.summary.firstDerivativeError.value << ","
        << result.toleranceOscillatory.analysis.summary.firstDerivativeError.value << ","
        << result.testCase.summary.firstDerivativeError.value << "\n";
    out << "tolerance_max_abs_F''_minus_S''," << result.toleranceMain.analysis.summary.secondDerivativeError.value << ","
        << result.toleranceOscillatory.analysis.summary.secondDerivativeError.value << ","
        << result.testCase.summary.secondDerivativeError.value << "\n";
    out << "order_F," << result.convergenceMain.functionOrder << "," << result.convergenceOscillatory.functionOrder << ",0\n";
    out << "order_F'," << result.convergenceMain.firstDerivativeOrder << "," << result.convergenceOscillatory.firstDerivativeOrder << ",0\n";
    out << "order_F''," << result.convergenceMain.secondDerivativeOrder << "," << result.convergenceOscillatory.secondDerivativeOrder << ",0\n";
}

std::vector<int> sanitizeConvergenceSegments(std::vector<int> values) {
    values.erase(std::remove_if(values.begin(), values.end(), [](int value) { return value <= 0; }), values.end());
    if (values.empty()) {
        values = {8, 16, 32, 64, 128, 256};
    }
    std::sort(values.begin(), values.end());
    values.erase(std::unique(values.begin(), values.end()), values.end());
    return values;
}

void validateInput(InputData& input) {
    if (input.testSegments <= 0) {
        throw std::runtime_error("testSegments must be positive");
    }
    if (input.baseSegments <= 0) {
        throw std::runtime_error("baseSegments must be positive");
    }
    if (input.controlMultiplier <= 0) {
        throw std::runtime_error("controlMultiplier must be positive");
    }
    if (input.tolerance <= 0.0) {
        throw std::runtime_error("tolerance must be positive");
    }
    if (input.searchStartSegments <= 0) {
        throw std::runtime_error("searchStartSegments must be positive");
    }
    if (input.searchMultiplier < 2) {
        throw std::runtime_error("searchMultiplier must be at least 2");
    }
    if (input.searchMaxSegments < input.searchStartSegments) {
        throw std::runtime_error("searchMaxSegments must be >= searchStartSegments");
    }
    input.convergenceSegments = sanitizeConvergenceSegments(input.convergenceSegments);
}

}  // namespace

InputData parseInputJson(const std::string& path) {
    const std::string text = readTextFile(path);

    InputData input;
    input.testSegments = parseInt(text, "testSegments", input.testSegments);
    input.baseSegments = parseInt(text, "baseSegments", input.baseSegments);
    input.controlMultiplier = parseInt(text, "controlMultiplier", input.controlMultiplier);
    input.tolerance = parseNumber(text, "tolerance", input.tolerance);
    input.convergenceSegments = parseIntArray(text, "convergenceSegments", input.convergenceSegments);
    input.searchStartSegments = parseInt(text, "searchStartSegments", input.searchStartSegments);
    input.searchMultiplier = parseInt(text, "searchMultiplier", input.searchMultiplier);
    input.searchMaxSegments = parseInt(text, "searchMaxSegments", input.searchMaxSegments);
    input.includeSecondDerivative = parseBool(text, "includeSecondDerivative", input.includeSecondDerivative);

    validateInput(input);
    return input;
}

ProjectResult runProjectAnalysis(const InputData& inputData) {
    InputData input = inputData;
    validateInput(input);

    const CaseDefinition testDef = makeCaseDefinition(FunctionKind::TestPiecewise);
    const CaseDefinition mainDef = makeCaseDefinition(FunctionKind::Main);
    const CaseDefinition oscillatoryDef = makeCaseDefinition(FunctionKind::Oscillatory);

    ProjectResult result;
    result.input = input;
    result.testCase = analyzeCase(testDef, input.testSegments, input.controlMultiplier, input.tolerance, input.includeSecondDerivative);
    result.mainCase = analyzeCase(mainDef, input.baseSegments, input.controlMultiplier, input.tolerance, input.includeSecondDerivative);
    result.oscillatoryCase =
        analyzeCase(oscillatoryDef, input.baseSegments, input.controlMultiplier, input.tolerance, input.includeSecondDerivative);
    result.toleranceMain = findToleranceCase(
        mainDef,
        input.searchStartSegments,
        input.searchMultiplier,
        input.searchMaxSegments,
        input.controlMultiplier,
        input.tolerance,
        input.includeSecondDerivative);
    result.toleranceOscillatory = findToleranceCase(
        oscillatoryDef,
        input.searchStartSegments,
        input.searchMultiplier,
        input.searchMaxSegments,
        input.controlMultiplier,
        input.tolerance,
        input.includeSecondDerivative);
    result.convergenceMain =
        buildConvergenceStudy(mainDef, input.convergenceSegments, input.controlMultiplier, input.includeSecondDerivative);
    result.convergenceOscillatory =
        buildConvergenceStudy(oscillatoryDef, input.convergenceSegments, input.controlMultiplier, input.includeSecondDerivative);
    return result;
}

void writeResultJson(const std::string& outputPath, const ProjectResult& result) {
    std::ofstream out(outputPath);
    if (!out) {
        throw std::runtime_error("Cannot write output JSON: " + outputPath);
    }

    out << "{\n";
    out << "\"variant\":{"
        << "\"number\":6,"
        << "\"a\":1,"
        << "\"b\":" << std::setprecision(16) << kPi << ","
        << "\"f\":\"sin(x + 1) / x\""
        << "},\n";

    out << "\"input\":{"
        << "\"testSegments\":" << result.input.testSegments << ","
        << "\"baseSegments\":" << result.input.baseSegments << ","
        << "\"controlMultiplier\":" << result.input.controlMultiplier << ","
        << "\"tolerance\":" << std::setprecision(16) << result.input.tolerance << ","
        << "\"searchStartSegments\":" << result.input.searchStartSegments << ","
        << "\"searchMultiplier\":" << result.input.searchMultiplier << ","
        << "\"searchMaxSegments\":" << result.input.searchMaxSegments << ","
        << "\"includeSecondDerivative\":" << (result.input.includeSecondDerivative ? "true" : "false") << ","
        << "\"convergenceSegments\":[";
    for (size_t i = 0; i < result.input.convergenceSegments.size(); ++i) {
        if (i > 0) {
            out << ",";
        }
        out << result.input.convergenceSegments[i];
    }
    out << "]},\n";

    out << "\"testCase\":";
    writeCaseJson(out, result.testCase);
    out << ",\n";
    out << "\"mainCase\":";
    writeCaseJson(out, result.mainCase);
    out << ",\n";
    out << "\"oscillatoryCase\":";
    writeCaseJson(out, result.oscillatoryCase);
    out << ",\n";
    out << "\"toleranceMain\":";
    writeSearchJson(out, result.toleranceMain);
    out << ",\n";
    out << "\"toleranceOscillatory\":";
    writeSearchJson(out, result.toleranceOscillatory);
    out << ",\n";
    out << "\"convergenceMain\":";
    writeConvergenceJson(out, result.convergenceMain);
    out << ",\n";
    out << "\"convergenceOscillatory\":";
    writeConvergenceJson(out, result.convergenceOscillatory);
    out << "\n}\n";
}

void writeCsvTables(const std::string& outDir, const ProjectResult& result) {
    const std::filesystem::path base(outDir);
    std::filesystem::create_directories(base);

    writeCaseCoefficientCsv(base / "test_coefficients.csv", result.testCase);
    writeCaseComparisonCsv(base / "test_comparison.csv", result.testCase);
    writeCaseSecondDerivativeCsv(base / "test_second_derivative.csv", result.testCase);

    writeCaseCoefficientCsv(base / "main_coefficients.csv", result.mainCase);
    writeCaseComparisonCsv(base / "main_comparison.csv", result.mainCase);
    writeCaseSecondDerivativeCsv(base / "main_second_derivative.csv", result.mainCase);

    writeCaseCoefficientCsv(base / "oscillatory_coefficients.csv", result.oscillatoryCase);
    writeCaseComparisonCsv(base / "oscillatory_comparison.csv", result.oscillatoryCase);
    writeCaseSecondDerivativeCsv(base / "oscillatory_second_derivative.csv", result.oscillatoryCase);

    writeCaseCoefficientCsv(base / "tolerance_main_coefficients.csv", result.toleranceMain.analysis);
    writeCaseComparisonCsv(base / "tolerance_main_comparison.csv", result.toleranceMain.analysis);
    writeCaseSecondDerivativeCsv(base / "tolerance_main_second_derivative.csv", result.toleranceMain.analysis);

    writeCaseCoefficientCsv(base / "tolerance_oscillatory_coefficients.csv", result.toleranceOscillatory.analysis);
    writeCaseComparisonCsv(base / "tolerance_oscillatory_comparison.csv", result.toleranceOscillatory.analysis);
    writeCaseSecondDerivativeCsv(base / "tolerance_oscillatory_second_derivative.csv", result.toleranceOscillatory.analysis);

    writeConvergenceCsv(base / "convergence_main.csv", result.convergenceMain);
    writeConvergenceCsv(base / "convergence_oscillatory.csv", result.convergenceOscillatory);
    writeOverviewCsv(base / "table4_overview.csv", result);
}
