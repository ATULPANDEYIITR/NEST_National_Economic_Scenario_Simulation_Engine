#include <algorithm>
#include <cmath>
#include <cstdlib>
#include <iomanip>
#include <iostream>
#include <stdexcept>
#include <string>

namespace {

struct Inputs {
    int years = 5;
    double gdp = 3500.0;
    double growth = 6.5;
    double inflation = 4.5;
    double debt = 82.0;
    double policy_rate = 6.5;
    double fiscal_balance = -5.2;
};

double parse_number(const std::string& value, const std::string& name) {
    std::size_t parsed = 0;
    const double number = std::stod(value, &parsed);
    if (parsed != value.size() || !std::isfinite(number)) {
        throw std::invalid_argument(name + " must be a finite number");
    }
    return number;
}

void print_help() {
    std::cout << "NEST C++17 deterministic scenario runner\n"
              << "Usage: nest-cpp [--years N] [--gdp USD_BN] [--growth PCT] "
              << "[--inflation PCT] [--debt PCT] [--rate PCT]\n"
              << "All rates and ratios are percentages. Output is CSV.\n";
}

Inputs parse_args(int argc, char** argv) {
    Inputs inputs;
    for (int index = 1; index < argc; ++index) {
        const std::string option(argv[index]);
        if (option == "--help" || option == "-h") {
            print_help();
            std::exit(0);
        }
        if (index + 1 >= argc) {
            throw std::invalid_argument("Missing value for " + option);
        }
        const std::string value(argv[++index]);
        if (option == "--years") {
            const double parsed = parse_number(value, option);
            if (std::floor(parsed) != parsed || parsed < 1.0 || parsed > 20.0) {
                throw std::invalid_argument("--years must be an integer from 1 to 20");
            }
            inputs.years = static_cast<int>(parsed);
        } else if (option == "--gdp") {
            inputs.gdp = parse_number(value, option);
        } else if (option == "--growth") {
            inputs.growth = parse_number(value, option);
        } else if (option == "--inflation") {
            inputs.inflation = parse_number(value, option);
        } else if (option == "--debt") {
            inputs.debt = parse_number(value, option);
        } else if (option == "--rate") {
            inputs.policy_rate = parse_number(value, option);
        } else {
            throw std::invalid_argument("Unknown option: " + option);
        }
    }
    if (inputs.gdp <= 0.0 || inputs.gdp > 1'000'000'000.0) {
        throw std::invalid_argument("--gdp must be greater than 0 and at most 1,000,000,000");
    }
    if (inputs.growth < -10.0 || inputs.growth > 25.0) {
        throw std::invalid_argument("--growth must be between -10 and 25");
    }
    if (inputs.inflation < -10.0 || inputs.inflation > 100.0) {
        throw std::invalid_argument("--inflation must be between -10 and 100");
    }
    if (inputs.debt < 0.0 || inputs.debt > 500.0) {
        throw std::invalid_argument("--debt must be between 0 and 500");
    }
    if (inputs.policy_rate < 0.0 || inputs.policy_rate > 30.0) {
        throw std::invalid_argument("--rate must be between 0 and 30");
    }
    return inputs;
}

}  // namespace

int main(int argc, char** argv) {
    try {
        Inputs inputs = parse_args(argc, argv);
        std::cout << "year,nominal_gdp_usd_bn,real_growth_pct,inflation_pct,debt_to_gdp_pct\n";
        std::cout << std::fixed << std::setprecision(3);
        for (int year = 1; year <= inputs.years; ++year) {
            const double decay = std::pow(0.78, static_cast<double>(year - 1));
            const double policy = inputs.policy_rate;
            const double real_growth = std::clamp(
                inputs.growth - 0.12 * (policy - 5.0), -20.0, 25.0);
            inputs.inflation = std::clamp(
                inputs.inflation + 0.10 * (policy - 5.0)
                    - 0.18 * (inputs.inflation - 4.0) * decay,
                -20.0, 100.0);
            const double nominal_growth =
                ((1.0 + real_growth / 100.0) * (1.0 + inputs.inflation / 100.0) - 1.0) * 100.0;
            inputs.gdp *= 1.0 + nominal_growth / 100.0;
            const double effective_interest = std::max(0.0, policy - 1.25);
            inputs.debt = std::max(
                0.0,
                inputs.debt * (1.0 + effective_interest / 100.0)
                    / (1.0 + nominal_growth / 100.0) - inputs.fiscal_balance);
            std::cout << year << ',' << inputs.gdp << ',' << real_growth << ','
                      << inputs.inflation << ',' << inputs.debt << '\n';
        }
        return 0;
    } catch (const std::exception& error) {
        std::cerr << "Error: " << error.what() << '\n';
        return 2;
    }
}
