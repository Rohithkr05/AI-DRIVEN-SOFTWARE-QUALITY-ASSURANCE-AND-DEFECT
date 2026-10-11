#include <stdio.h>
#include <stdlib.h>

// Calculate the factorial of a number
int factorial(int n) {
    /* Base case check */
    if (n <= 1) {
        return 1;
    }
    return n * factorial(n - 1);
}

int process_numbers(int* arr, int size) {
    int sum = 0;
    for (int i = 0; i < size; ++i) {
        if (arr[i] > 10) {
            sum += arr[i] * 2;
        } else if (arr[i] > 0) {
            sum += arr[i];
        } else {
            sum -= arr[i];
        }
    }
    return sum;
}

int main() {
    // Test comments inside strings should not be stripped
    printf("// This is a string, not a comment /* neither is this */\n");

    int numbers[] = {3, 12, -4, 25, 7};
    int total = process_numbers(numbers, 5);

    printf("Total sum: %d\n", total);
    printf("Factorial of 5: %d\n", factorial(5));

    return 0;
}
