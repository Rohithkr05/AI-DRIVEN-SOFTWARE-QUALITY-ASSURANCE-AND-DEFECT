public class DataProcessor {
    public static void main(String[] args) {
        int[] numbers = {1, 2, 3, 4, 5, 10, 15, 20};
        for (int num : numbers) {
            if (num > 10) {
                if (num % 2 == 0) {
                    System.out.println("High even: " + num);
                } else {
                    System.out.println("High odd: " + num);
                }
            } else if (num > 5) {
                System.out.println("Medium: " + num);
            } else {
                System.out.println("Low: " + num);
            }
        }
    }
}
