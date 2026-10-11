public class HighRiskTest {

    public static void main(String[] args) {

        int a = 10;
        int b = 20;
        int c = 30;

        if (a > 5) {

            if (b > 10) {

                if (c > 20) {

                    if (a + b > 20) {

                        for (int i = 0; i < 10; i++) {

                            for (int j = 0; j < 10; j++) {

                                for (int k = 0; k < 10; k++) {

                                    System.out.println(
                                        i + j + k
                                    );

                                }
                            }
                        }
                    }
                }
            }
        }
    }
}