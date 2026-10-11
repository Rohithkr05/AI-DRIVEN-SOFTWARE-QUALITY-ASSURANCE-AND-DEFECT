#include <iostream>

int compute_factorial(int n) {
    if (n <= 1) return 1;
    return n * compute_factorial(n - 1);
}

int main() {
    std::cout << "Factorial: " << compute_factorial(4) << std::endl;
    return 0;
}
