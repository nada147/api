import java.math.BigInteger;
import java.nio.file.Files;
import java.nio.file.Path;
import java.security.KeyPair;
import java.security.KeyPairGenerator;
import java.security.interfaces.RSAPrivateCrtKey;
import java.util.Arrays;
import java.util.Base64;

public final class GenerateDevJwks {
  private static String base64Url(BigInteger value) {
    byte[] bytes = value.toByteArray();
    if (bytes.length > 1 && bytes[0] == 0) {
      bytes = Arrays.copyOfRange(bytes, 1, bytes.length);
    }
    return Base64.getUrlEncoder().withoutPadding().encodeToString(bytes);
  }

  public static void main(String[] args) throws Exception {
    KeyPairGenerator generator = KeyPairGenerator.getInstance("RSA");
    generator.initialize(2048);
    KeyPair pair = generator.generateKeyPair();
    RSAPrivateCrtKey privateKey = (RSAPrivateCrtKey) pair.getPrivate();
    String jwk =
        String.format(
            "{\"keys\":[{\"kty\":\"RSA\",\"kid\":\"crapi-dev-local\",\"alg\":\"RS256\",\"use\":\"sig\","
                + "\"n\":\"%s\",\"e\":\"%s\",\"d\":\"%s\",\"p\":\"%s\",\"q\":\"%s\","
                + "\"dp\":\"%s\",\"dq\":\"%s\",\"qi\":\"%s\"}]}%n",
            base64Url(privateKey.getModulus()),
            base64Url(privateKey.getPublicExponent()),
            base64Url(privateKey.getPrivateExponent()),
            base64Url(privateKey.getPrimeP()),
            base64Url(privateKey.getPrimeQ()),
            base64Url(privateKey.getPrimeExponentP()),
            base64Url(privateKey.getPrimeExponentQ()),
            base64Url(privateKey.getCrtCoefficient()));

    Path output = Path.of(args[0]);
    Files.createDirectories(output.getParent());
    Files.writeString(output, jwk);
  }
}
