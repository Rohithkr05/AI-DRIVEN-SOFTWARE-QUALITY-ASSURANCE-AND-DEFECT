#include <iostream>

int add_values(int a, int b) {
    int sum = 0;
    for (int i = 0; i < b; ++i) {
        if (i % 2 == 0) {
            sum += a;
        } else {
            sum += 1;
        }
    }
    return sum;
}

int main() {
    std::cout << "Sum: " << add_values(3, 5) << std::endl;
    return 0;
}
