package com.ecommerce.bootstrap;

import com.ecommerce.category.repository.CategoryRepository;
import com.ecommerce.product.repository.ProductRepository;
import org.junit.jupiter.api.Test;
import org.springframework.boot.test.context.runner.ApplicationContextRunner;

import static org.assertj.core.api.Assertions.assertThat;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.verifyNoInteractions;

class DatabaseSeederConditionTest {
    private final CategoryRepository categories = mock(CategoryRepository.class);
    private final ProductRepository products = mock(ProductRepository.class);
    private final ApplicationContextRunner context = new ApplicationContextRunner()
            .withBean(CategoryRepository.class, () -> categories)
            .withBean(ProductRepository.class, () -> products)
            .withUserConfiguration(DatabaseSeeder.class);

    @Test
    void skipsSeedByDefault() {
        context.run(ctx -> assertThat(ctx).doesNotHaveBean(DatabaseSeeder.class));
        verifyNoInteractions(categories, products);
    }

    @Test
    void skipsSeedWhenDisabled() {
        context.withPropertyValues("app.seed.enabled=false")
                .run(ctx -> assertThat(ctx).doesNotHaveBean(DatabaseSeeder.class));
        verifyNoInteractions(categories, products);
    }

    @Test
    void registersRunnerOnlyWhenExplicitlyEnabled() {
        context.withPropertyValues("app.seed.enabled=true")
                .run(ctx -> assertThat(ctx).hasSingleBean(DatabaseSeeder.class));
    }
}
