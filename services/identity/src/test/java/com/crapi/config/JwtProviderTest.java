package com.crapi.config;

import static org.junit.Assert.assertFalse;
import static org.junit.Assert.assertNotNull;
import static org.junit.Assert.assertTrue;

import com.crapi.entity.User;
import com.crapi.enums.ERole;
import com.nimbusds.jose.JWSAlgorithm;
import com.nimbusds.jose.JWSHeader;
import com.nimbusds.jose.crypto.MACSigner;
import com.nimbusds.jose.crypto.RSASSASigner;
import com.nimbusds.jose.jwk.JWKSet;
import com.nimbusds.jose.jwk.RSAKey;
import com.nimbusds.jwt.JWTClaimsSet;
import com.nimbusds.jwt.PlainJWT;
import com.nimbusds.jwt.SignedJWT;
import java.nio.charset.StandardCharsets;
import java.security.KeyPair;
import java.security.KeyPairGenerator;
import java.time.Instant;
import java.util.Base64;
import java.util.Date;
import org.junit.Test;
import org.springframework.test.util.ReflectionTestUtils;

public class JwtProviderTest {

  @Test
  public void validatesOnlyUnexpiredRs256TokensSignedByConfiguredKey() throws Exception {
    KeyPair trustedKey = newKeyPair();
    JwtProvider provider = newProvider(trustedKey);

    assertTrue(
        provider.validateJwtToken(
            signedToken(trustedKey, Date.from(Instant.now().plusSeconds(60)))));
    assertFalse(
        provider.validateJwtToken(
            signedToken(trustedKey, Date.from(Instant.now().minusSeconds(1)))));
    assertFalse(
        provider.validateJwtToken(
            signedToken(newKeyPair(), Date.from(Instant.now().plusSeconds(60)))));
    assertFalse(
        provider.validateJwtToken(
            new PlainJWT(claims(Date.from(Instant.now().plusSeconds(60)))).serialize()));

    SignedJWT hmacToken =
        new SignedJWT(
            new JWSHeader(JWSAlgorithm.HS256), claims(Date.from(Instant.now().plusSeconds(60))));
    hmacToken.sign(
        new MACSigner("test-hmac-secret-that-is-long-enough".getBytes(StandardCharsets.UTF_8)));
    assertFalse(provider.validateJwtToken(hmacToken.serialize()));
  }

  @Test
  public void generatedApiKeysContainAnExpiration() throws Exception {
    KeyPair keyPair = newKeyPair();
    JwtProvider provider = newProvider(keyPair);
    ReflectionTestUtils.setField(provider, "keyPair", keyPair);
    ReflectionTestUtils.setField(provider, "jwtExpiration", "60000");

    User user = new User("user@example.test", "5550100", "not-a-real-password", ERole.ROLE_USER);
    String apiKey = provider.generateApiKey(user);

    assertTrue(provider.validateJwtToken(apiKey));
    assertNotNull(SignedJWT.parse(apiKey).getJWTClaimsSet().getExpirationTime());
  }

  private static JwtProvider newProvider(KeyPair keyPair) throws Exception {
    RSAKey jwk =
        new RSAKey.Builder((java.security.interfaces.RSAPublicKey) keyPair.getPublic())
            .privateKey((java.security.interfaces.RSAPrivateKey) keyPair.getPrivate())
            .keyID("test-key")
            .algorithm(JWSAlgorithm.RS256)
            .build();
    String jwks = new JWKSet(jwk).toString();
    String encoded = Base64.getEncoder().encodeToString(jwks.getBytes(StandardCharsets.UTF_8));
    return new JwtProvider(encoded);
  }

  private static KeyPair newKeyPair() throws Exception {
    KeyPairGenerator generator = KeyPairGenerator.getInstance("RSA");
    generator.initialize(2048);
    return generator.generateKeyPair();
  }

  private static String signedToken(KeyPair keyPair, Date expiration) throws Exception {
    SignedJWT token =
        new SignedJWT(
            new JWSHeader.Builder(JWSAlgorithm.RS256).keyID("test-key").build(),
            claims(expiration));
    token.sign(new RSASSASigner(keyPair.getPrivate()));
    return token.serialize();
  }

  private static JWTClaimsSet claims(Date expiration) {
    return new JWTClaimsSet.Builder()
        .subject("user@example.test")
        .issueTime(new Date())
        .expirationTime(expiration)
        .build();
  }
}
