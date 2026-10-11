#include <iostream>
#include <vector>
#include <string>

// A simple C++ calculator class
class QualityCalculator {
private:
    int threshold;

public:
    QualityCalculator(int t) : threshold(t) {}

    int evaluate(const std::vector<int>& items) {
        int count = 0;
        for (size_t i = 0; i < items.size(); ++i) {
            if (items[i] > threshold && items[i] % 2 == 0) {
                count += items[i] * 2;
            } else if (items[i] > 0 || items[i] == -1) {
                count += items[i];
            } else {
                count -= 1;
            }
        }
        return count;
    }
};

int main() {
    /* Multi-line comment block
       testing C++ analysis */
    std::string text = "// not a comment /* string literal */";
    std::cout << text << std::endl;

    QualityCalculator calc(10);
    std::vector<int> data = {4, 12, 15, -1, 20};

    int result = calc.evaluate(data);
    std::cout << "Result: " << result << std::endl;

    return 0;
}
