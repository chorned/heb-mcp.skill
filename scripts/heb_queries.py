#!/usr/bin/env python3
"""
scripts/heb_queries.py

Full GraphQL query and mutation documents for H-E-B.
Used for Apollo Automatic Persisted Queries (APQ) fallback when the server
returns PERSISTED_QUERY_NOT_FOUND.
"""

CART_ESTIMATED_QUERY = """query cartEstimated($orderId: String, $userIsLoggedIn: Boolean! = false, $cartParameters: CartParametersInput) {
  cartV2(orderId: $orderId, cartParameters: $cartParameters) {
    ...CartWithCouponsFragment
    ... on CartError {
      code
      title
      message
      __typename
    }
    __typename
  }
}

fragment CartWithCouponsFragment on Cart {
  ...CartFragment
  items {
    id
    coupons {
      ...BaseCoupon
      __typename
    }
    product {
      id
      storeId
      shoppingContext
      inAssortment
      inventory {
        inventoryState
        __typename
      }
      SKUs {
        id
        customerFriendlySize
        weightSelectionIncrements
        productAvailability
        twelveDigitUPC
        contextPrices {
          ...PricingContextFragment
          __typename
        }
        __typename
      }
      __typename
    }
    purchasePreference {
      preferenceId
      subtext
      __typename
    }
    __typename
  }
  ...CartBackupSubsFragment
  ...CheckoutStepRequiredFieldsFragment
  __typename
}

fragment CartFragment on Cart {
  id
  currentTime
  ...CartPriceSummaryFragment
  ...CartItemsFragment
  ...CartSummaryFragment
  ...CartFulfillmentFragment
  messages {
    ...CartMessagesFragment
    __typename
  }
  __typename
}

fragment CartItemsFragment on Cart {
  id
  items {
    ...CartItemFragment
    __typename
  }
  __typename
}

fragment CartItemFragment on CartItem {
  id
  configId
  itemNote
  quantity
  estimatedWeight
  allowSubstitution
  optionChoices {
    optionId
    quantity
    __typename
  }
  purchasePreference {
    id
    preferenceId
    subtext
    text
    __typename
  }
  itemPrice {
    isOnSale
    isPriceCut
    isDiscounted
    adjustments {
      id
      couponId
      displayName
      __typename
    }
    salePrice {
      amount
      formattedAmount
      unit
      __typename
    }
    listPrice {
      amount
      formattedAmount
      unit
      __typename
    }
    adjustedTotal {
      formattedAmount
      __typename
    }
    rawTotal {
      formattedAmount
      __typename
    }
    __typename
  }
  product {
    id
    storeId
    shoppingContext
    bestAvailable
    isEbtSnapProduct
    thumbnailImageUrl
    fullDisplayName
    pricedByWeight
    inStock: isAvailableForCheckout
    onAd
    productCategory {
      id
      name
      __typename
    }
    productImageUrls {
      url
      size
      __typename
    }
    productPageURL
    maximumOrderQuantity
    minimumOrderQuantity
    optionGroups {
      id
      name
      options {
        id
        name
        isOutOfStock
        isDefaultSelection
        price {
          formattedAmount
          amount
          __typename
        }
        __typename
      }
      __typename
    }
    __typename
  }
  sku {
    id
    customerFriendlySize
    weightSelectionIncrements
    twelveDigitUPC
    __typename
  }
  __typename
}

fragment CartSummaryFragment on Cart {
  id
  itemCount {
    total
    __typename
  }
  price {
    preTaxTotal {
      formattedAmount
      __typename
    }
    __typename
  }
  __typename
}

fragment CartFulfillmentFragment on Cart {
  id
  ageVerificationRequired
  containsAlcohol
  contactInfo {
    address1
    address2
    city
    nickname
    postalCode
    state
    allowAlcoholDelivery
    __typename
  }
  fulfillment {
    curbsideFulfillmentMode
    selectionState
    orderContext
    store {
      ...CurbsideStoreAddressFragment
      isEbtSnapEligible
      __typename
    }
    ... on DeliveryCartFulfillment {
      deliveryInstructions
      preferredDeliveryLocation
      deliveryAddress {
        address1
        address2
        city
        nickname
        postalCode
        state
        __typename
      }
      __typename
    }
    __typename
  }
  timeslot {
    id
    recordId
    allowAlcohol
    fulfillmentType
    date
    startTime
    endTime
    expiry
    startDateTime
    endDateTime
    expiryDateTime
    groupType
    shouldDisplayEstimate
    __typename
  }
  __typename
}

fragment CurbsideStoreAddressFragment on CurbsideStore {
  id
  name
  address1
  city
  state
  postalCode
  __typename
}

fragment CartPriceSummaryFragment on Cart {
  paymentGroups {
    paymentGroupId
    paymentMethod
    amount {
      amount
      formattedAmount
      __typename
    }
    remainingBalance {
      formattedAmount
      __typename
    }
    paymentAlias
    balanceLastUpdated
    __typename
  }
  fees {
    ...CartFeesFragment
    __typename
  }
  orderNote
  gratuity {
    formattedAmount
    __typename
  }
  price {
    preTaxTotal {
      displayName
      formattedAmount
      __typename
    }
    subtotal {
      displayName
      formattedAmount
      __typename
    }
    retailSubtotal {
      displayName
      formattedAmount
      __typename
    }
    savings {
      amount {
        formattedAmount
        __typename
      }
      code
      displayName
      __typename
    }
    totalDiscounts {
      formattedAmount
      __typename
    }
    retailDiscountTotal {
      displayName
      formattedAmount
      __typename
    }
    saleDiscountTotal {
      displayName
      formattedAmount
      __typename
    }
    ebtSnapSubtotal {
      formattedAmount
      __typename
    }
    nonEbtSnapItemSubtotal {
      formattedAmount
      __typename
    }
    ebtSurcharge {
      message
      amount {
        formattedAmount
        __typename
      }
      __typename
    }
    totalOnGiftCards {
      formattedAmount
      __typename
    }
    tax {
      formattedAmount
      __typename
    }
    __typename
  }
  __typename
}

fragment CartFeesFragment on Fees {
  displayName
  id
  feeType
  priceInfo {
    totalAmount {
      formattedAmount
      __typename
    }
    listPrice {
      amount
      displayName
      formattedAmount
      __typename
    }
    __typename
  }
  feeDescription
  __typename
}

fragment CartMessagesFragment on CartMessage {
  message
  title
  code
  link {
    text
    url
    __typename
  }
  __typename
}

fragment BaseCoupon on CouponV2 {
  ...CDPHeroFragment
  ...CompletionProgressFragment
  id
  groupDetails {
    groupId
    groupDescription
    __typename
  }
  description
  shortDescription
  imageUrl
  expirationDate: lastValidCSTRedemptionDate
  termsAndConditions
  marketingType
  __typename
}

fragment CDPHeroFragment on CouponV2 {
  id
  description
  type
  imageUrl
  expirationDate: lastValidCSTRedemptionDate
  redemptionLimit
  redemptionAvailability
  shortDescription
  ...CouponClipButtonFragment
  __typename
}

fragment CouponClipButtonFragment on CouponV2 {
  id
  description
  type
  clippedStatus @include(if: $userIsLoggedIn)
  redemptionAvailability
  redemptionStatus @include(if: $userIsLoggedIn)
  redemptionLimit
  printStatuses
  marketingType
  justForYou @include(if: $userIsLoggedIn)
  groupDetails {
    groupId
    __typename
  }
  ...CompletionProgressFragment
  __typename
}

fragment CompletionProgressFragment on CouponV2 {
  id
  completionProgress: completionProgressV2 @include(if: $userIsLoggedIn) {
    completionState
    ...CompletionProgressBuy
    ...CompletionProgressReward
    __typename
  }
  redemptionAvailability
  reward {
    __typename
  }
  __typename
}

fragment CompletionProgressBuy on CompletionProgressV2 {
  buyCompletion: buy {
    percentage
    remaining {
      ... on CompletionDollarAmountRemaining {
        amount
        __typename
      }
      ... on CompletionQuantityRemaining {
        quantity
        __typename
      }
      __typename
    }
    __typename
  }
  __typename
}

fragment CompletionProgressReward on CompletionProgressV2 {
  rewardCompletion: reward {
    percentage
    remaining {
      ... on CompletionDollarAmountRemaining {
        amount
        __typename
      }
      ... on CompletionQuantityRemaining {
        quantity
        __typename
      }
      __typename
    }
    __typename
  }
  __typename
}

fragment CartBackupSubsFragment on Cart {
  id
  items {
    ...CartBackupSubFragment
    __typename
  }
  __typename
}

fragment CartBackupSubFragment on CartItem {
  id
  backupSubstitution {
    product {
      ...ProductCardFragment
      ...ProductAvailabilityFragment
      inStock: isAvailableForCheckout
      thumbnailImageUrl
      __typename
    }
    itemPrice {
      unitPriceDifference {
        unit
        formattedAmount
        amount
        __typename
      }
      __typename
    }
    purchasePreference {
      preferenceId
      text
      subtext
      __typename
    }
    ... on QuantitySubstitution {
      quantity
      __typename
    }
    ... on WeightSubstitution {
      estimatedWeight
      __typename
    }
    __typename
  }
  __typename
}

fragment ProductCardFragment on Product {
  id
  storeId
  shoppingContext
  fullDisplayName
  fullCategoryHierarchy
  minimumOrderQuantity
  maximumOrderQuantity
  bestAvailable
  onAd
  isNew
  pricedByWeight
  showCouponFlag
  inAssortment
  isEbtSnapProduct
  optionGroups {
    id
    __typename
  }
  productDescription
  productLocation {
    location
    __typename
  }
  pastPurchaseInfo {
    lastPurchaseDate
    inStoreLastPurchaseDate
    onlineLastPurchaseDate
    __typename
  }
  purchasePreferenceList {
    label
    purchasePreferences {
      preferenceId
      text
      subtext
      __typename
    }
    __typename
  }
  inventory {
    inventoryState
    __typename
  }
  brand {
    name
    isOwnBrand
    __typename
  }
  productCategory {
    id
    name
    __typename
  }
  productImageUrls {
    url
    size
    __typename
  }
  carouselImageUrls
  productPageURL
  SKUs {
    id
    weightSelectionIncrements
    contextPrices {
      ...PricingContextFragment
      __typename
    }
    productAvailability
    customerFriendlySize
    twelveDigitUPC
    __typename
  }
  productPlacementContext {
    ... on SponsoredEntityContext {
      adId
      ...SponsoredContextFragment
      __typename
    }
    ... on CrossSellProductContext {
      description
      __typename
    }
    __typename
  }
  analyticsProductProperties {
    isCrossSell
    isEveryDayLowPrice
    isLimitedTimeOffer
    isOwnBrandUpsell
    placementStrategy
    __typename
  }
  __typename
}

fragment PricingContextFragment on ItemPrice {
  context
  isOnSale
  isPriceCut
  priceType
  listPrice {
    ...PriceFieldsFragment
    __typename
  }
  salePrice {
    ...PriceFieldsFragment
    __typename
  }
  unitListPrice {
    ...PriceFieldsFragment
    __typename
  }
  unitSalePrice {
    ...PriceFieldsFragment
    __typename
  }
  __typename
}

fragment PriceFieldsFragment on DisplayPrice {
  unit
  formattedAmount
  amount
  __typename
}

fragment SponsoredTrackingUrlFragment on SponsoredTrackingUrl {
  eventType
  url
  __typename
}

fragment SponsoredContextFragment on SponsoredEntityContext {
  adRequestId
  adServerLineItemId
  source
  hrmLineItemId
  trackingUrls {
    ...SponsoredTrackingUrlFragment
    __typename
  }
  __typename
}

fragment ProductAvailabilityFragment on Product {
  availability {
    schedule
    unavailabilityReasons {
      ... on ScheduledBlackout {
        title
        message
        __typename
      }
      ... on Outage {
        title
        message
        __typename
      }
      ... on AlcoholDeliveryUnavailableAtAddress {
        title
        message
        __typename
      }
      ... on LeadTime {
        title
        message
        __typename
      }
      __typename
    }
    __typename
  }
  __typename
}

fragment CheckoutStepRequiredFieldsFragment on Cart {
  price {
    preTaxTotal {
      amount
      __typename
    }
    subtotal {
      amount
      __typename
    }
    retailSubtotal {
      amount
      __typename
    }
    savings {
      amount {
        amount
        __typename
      }
      __typename
    }
    totalDiscounts {
      amount
      __typename
    }
    retailDiscountTotal {
      amount
      __typename
    }
    saleDiscountTotal {
      amount
      __typename
    }
    __typename
  }
  items {
    itemPrice {
      listPrice {
        amount
        __typename
      }
      discountAmount {
        amount
        __typename
      }
      __typename
    }
    product {
      id
      storeId
      shoppingContext
      brand {
        isOwnBrand
        name
        __typename
      }
      fullCategoryHierarchy
      showCouponFlag
      onAd
      productPlacementContext {
        ... on SponsoredEntityContext {
          adRequestId
          __typename
        }
        ... on CrossSellProductContext {
          description
          __typename
        }
        __typename
      }
      pastPurchaseInfo {
        lastPurchaseDate
        __typename
      }
      __typename
    }
    coupons {
      id
      completionProgress: completionProgressV2 @include(if: $userIsLoggedIn) {
        completionState
        __typename
      }
      __typename
    }
    __typename
  }
  __typename
}
"""

CART_ITEM_V2_MUTATION = """mutation cartItemV2(
  $productId: String!
  $skuId: String!
  $weight: Float
  $note: String
  $quantity: Int
  $purchasePreferenceId: String
  $allowSubstitution: Boolean
  $parentOrderId: String
  $userIsLoggedIn: Boolean = false
  $cartParameters: CartParametersInput
  $configId: ID
  $optionChoices: [ProductOptionChoiceInput!]
  $incremental: Boolean
) {
  addItemToCartV2(
    productId: $productId
    skuId: $skuId
    weight: $weight
    note: $note
    quantity: $quantity
    purchasePreferenceId: $purchasePreferenceId
    allowSubstitution: $allowSubstitution
    parentOrderId: $parentOrderId
    cartParameters: $cartParameters
    configId: $configId
    optionChoices: $optionChoices
    incremental: $incremental
  ) {
    ... on Cart {
      ...CartWithCouponsFragment
      __typename
    }
    ... on AddOnsCart {
      id
      maxAddOnItems
      remainingAddOnItems
      cart {
        ...CartWithCouponsFragment
        __typename
      }
      __typename
    }
    ... on AddItemToCartV2Error {
      message
      title
      code
      __typename
    }
    ... on AddItemToCartV2TimeslotError {
      message
      title
      errorCode: code
      __typename
    }
    __typename
  }
}

fragment CartWithCouponsFragment on Cart {
  ...CartFragment
  items {
    id
    coupons {
      ...BaseCoupon
      __typename
    }
    product {
      id
      storeId
      shoppingContext
      inAssortment
      inventory {
        inventoryState
        __typename
      }
      SKUs {
        id
        customerFriendlySize
        weightSelectionIncrements
        productAvailability
        twelveDigitUPC
        contextPrices {
          ...PricingContextFragment
          __typename
        }
        __typename
      }
      __typename
    }
    purchasePreference {
      preferenceId
      subtext
      __typename
    }
    __typename
  }
  ...CartBackupSubsFragment
  ...CheckoutStepRequiredFieldsFragment
  __typename
}

fragment CartFragment on Cart {
  id
  currentTime
  ...CartPriceSummaryFragment
  ...CartItemsFragment
  ...CartSummaryFragment
  ...CartFulfillmentFragment
  messages {
    ...CartMessagesFragment
    __typename
  }
  __typename
}

fragment CartItemsFragment on Cart {
  id
  items {
    ...CartItemFragment
    __typename
  }
  __typename
}

fragment CartItemFragment on CartItem {
  id
  configId
  itemNote
  quantity
  estimatedWeight
  allowSubstitution
  optionChoices {
    optionId
    quantity
    __typename
  }
  purchasePreference {
    id
    preferenceId
    subtext
    text
    __typename
  }
  itemPrice {
    isOnSale
    isPriceCut
    isDiscounted
    adjustments {
      id
      couponId
      displayName
      __typename
    }
    salePrice {
      amount
      formattedAmount
      unit
      __typename
    }
    listPrice {
      amount
      formattedAmount
      unit
      __typename
    }
    adjustedTotal {
      formattedAmount
      __typename
    }
    rawTotal {
      formattedAmount
      __typename
    }
    __typename
  }
  product {
    id
    storeId
    shoppingContext
    bestAvailable
    isEbtSnapProduct
    thumbnailImageUrl
    fullDisplayName
    pricedByWeight
    inStock: isAvailableForCheckout
    onAd
    productCategory {
      id
      name
      __typename
    }
    productImageUrls {
      url
      size
      __typename
    }
    productPageURL
    maximumOrderQuantity
    minimumOrderQuantity
    optionGroups {
      id
      name
      options {
        id
        name
        isOutOfStock
        isDefaultSelection
        price {
          formattedAmount
          amount
          __typename
        }
        __typename
      }
      __typename
    }
    __typename
  }
  sku {
    id
    customerFriendlySize
    weightSelectionIncrements
    twelveDigitUPC
    __typename
  }
  __typename
}

fragment CartSummaryFragment on Cart {
  id
  itemCount {
    total
    __typename
  }
  price {
    preTaxTotal {
      formattedAmount
      __typename
    }
    __typename
  }
  __typename
}

fragment CartFulfillmentFragment on Cart {
  id
  ageVerificationRequired
  containsAlcohol
  contactInfo {
    address1
    address2
    city
    nickname
    postalCode
    state
    allowAlcoholDelivery
    __typename
  }
  fulfillment {
    curbsideFulfillmentMode
    selectionState
    orderContext
    store {
      ...CurbsideStoreAddressFragment
      isEbtSnapEligible
      __typename
    }
    ... on DeliveryCartFulfillment {
      deliveryInstructions
      preferredDeliveryLocation
      deliveryAddress {
        address1
        address2
        city
        nickname
        postalCode
        state
        __typename
      }
      __typename
    }
    __typename
  }
  timeslot {
    id
    recordId
    allowAlcohol
    fulfillmentType
    date
    startTime
    endTime
    expiry
    startDateTime
    endDateTime
    expiryDateTime
    groupType
    shouldDisplayEstimate
    __typename
  }
  __typename
}

fragment CurbsideStoreAddressFragment on CurbsideStore {
  id
  name
  address1
  city
  state
  postalCode
  __typename
}

fragment CartPriceSummaryFragment on Cart {
  paymentGroups {
    paymentGroupId
    paymentMethod
    amount {
      amount
      formattedAmount
      __typename
    }
    remainingBalance {
      formattedAmount
      __typename
    }
    paymentAlias
    balanceLastUpdated
    __typename
  }
  fees {
    ...CartFeesFragment
    __typename
  }
  orderNote
  gratuity {
    formattedAmount
    __typename
  }
  price {
    preTaxTotal {
      displayName
      formattedAmount
      __typename
    }
    subtotal {
      displayName
      formattedAmount
      __typename
    }
    retailSubtotal {
      displayName
      formattedAmount
      __typename
    }
    savings {
      amount {
        formattedAmount
        __typename
      }
      code
      displayName
      __typename
    }
    totalDiscounts {
      formattedAmount
      __typename
    }
    retailDiscountTotal {
      displayName
      formattedAmount
      __typename
    }
    saleDiscountTotal {
      displayName
      formattedAmount
      __typename
    }
    ebtSnapSubtotal {
      formattedAmount
      __typename
    }
    nonEbtSnapItemSubtotal {
      formattedAmount
      __typename
    }
    ebtSurcharge {
      message
      amount {
        formattedAmount
        __typename
      }
      __typename
    }
    totalOnGiftCards {
      formattedAmount
      __typename
    }
    tax {
      formattedAmount
      __typename
    }
    __typename
  }
  __typename
}

fragment CartFeesFragment on Fees {
  displayName
  id
  feeType
  priceInfo {
    totalAmount {
      formattedAmount
      __typename
    }
    listPrice {
      amount
      displayName
      formattedAmount
      __typename
    }
    __typename
  }
  feeDescription
  __typename
}

fragment CartMessagesFragment on CartMessage {
  message
  title
  code
  link {
    text
    url
    __typename
  }
  __typename
}

fragment BaseCoupon on CouponV2 {
  ...CDPHeroFragment
  ...CompletionProgressFragment
  id
  groupDetails {
    groupId
    groupDescription
    __typename
  }
  description
  shortDescription
  imageUrl
  expirationDate: lastValidCSTRedemptionDate
  termsAndConditions
  marketingType
  __typename
}

fragment CDPHeroFragment on CouponV2 {
  id
  description
  type
  imageUrl
  expirationDate: lastValidCSTRedemptionDate
  redemptionLimit
  redemptionAvailability
  shortDescription
  ...CouponClipButtonFragment
  __typename
}

fragment CouponClipButtonFragment on CouponV2 {
  id
  description
  type
  clippedStatus @include(if: $userIsLoggedIn)
  redemptionAvailability
  redemptionStatus @include(if: $userIsLoggedIn)
  redemptionLimit
  printStatuses
  marketingType
  justForYou @include(if: $userIsLoggedIn)
  groupDetails {
    groupId
    __typename
  }
  ...CompletionProgressFragment
  __typename
}

fragment CompletionProgressFragment on CouponV2 {
  id
  completionProgress: completionProgressV2 @include(if: $userIsLoggedIn) {
    completionState
    ...CompletionProgressBuy
    ...CompletionProgressReward
    __typename
  }
  redemptionAvailability
  reward {
    __typename
  }
  __typename
}

fragment CompletionProgressBuy on CompletionProgressV2 {
  buyCompletion: buy {
    percentage
    remaining {
      ... on CompletionDollarAmountRemaining {
        amount
        __typename
      }
      ... on CompletionQuantityRemaining {
        quantity
        __typename
      }
      __typename
    }
    __typename
  }
  __typename
}

fragment CompletionProgressReward on CompletionProgressV2 {
  rewardCompletion: reward {
    percentage
    remaining {
      ... on CompletionDollarAmountRemaining {
        amount
        __typename
      }
      ... on CompletionQuantityRemaining {
        quantity
        __typename
      }
      __typename
    }
    __typename
  }
  __typename
}

fragment CartBackupSubsFragment on Cart {
  id
  items {
    ...CartBackupSubFragment
    __typename
  }
  __typename
}

fragment CartBackupSubFragment on CartItem {
  id
  backupSubstitution {
    product {
      ...ProductCardFragment
      ...ProductAvailabilityFragment
      inStock: isAvailableForCheckout
      thumbnailImageUrl
      __typename
    }
    itemPrice {
      unitPriceDifference {
        unit
        formattedAmount
        amount
        __typename
      }
      __typename
    }
    purchasePreference {
      preferenceId
      text
      subtext
      __typename
    }
    ... on QuantitySubstitution {
      quantity
      __typename
    }
    ... on WeightSubstitution {
      estimatedWeight
      __typename
    }
    __typename
  }
  __typename
}

fragment ProductCardFragment on Product {
  id
  storeId
  shoppingContext
  fullDisplayName
  fullCategoryHierarchy
  minimumOrderQuantity
  maximumOrderQuantity
  bestAvailable
  onAd
  isNew
  pricedByWeight
  showCouponFlag
  inAssortment
  isEbtSnapProduct
  optionGroups {
    id
    __typename
  }
  productDescription
  productLocation {
    location
    __typename
  }
  pastPurchaseInfo {
    lastPurchaseDate
    inStoreLastPurchaseDate
    onlineLastPurchaseDate
    __typename
  }
  purchasePreferenceList {
    label
    purchasePreferences {
      preferenceId
      text
      subtext
      __typename
    }
    __typename
  }
  inventory {
    inventoryState
    __typename
  }
  brand {
    name
    isOwnBrand
    __typename
  }
  productCategory {
    id
    name
    __typename
  }
  productImageUrls {
    url
    size
    __typename
  }
  carouselImageUrls
  productPageURL
  SKUs {
    id
    weightSelectionIncrements
    contextPrices {
      ...PricingContextFragment
      __typename
    }
    productAvailability
    customerFriendlySize
    twelveDigitUPC
    __typename
  }
  productPlacementContext {
    ... on SponsoredEntityContext {
      adId
      ...SponsoredContextFragment
      __typename
    }
    ... on CrossSellProductContext {
      description
      __typename
    }
    __typename
  }
  analyticsProductProperties {
    isCrossSell
    isEveryDayLowPrice
    isLimitedTimeOffer
    isOwnBrandUpsell
    placementStrategy
    __typename
  }
  __typename
}

fragment PricingContextFragment on ItemPrice {
  context
  isOnSale
  isPriceCut
  priceType
  listPrice {
    ...PriceFieldsFragment
    __typename
  }
  salePrice {
    ...PriceFieldsFragment
    __typename
  }
  unitListPrice {
    ...PriceFieldsFragment
    __typename
  }
  unitSalePrice {
    ...PriceFieldsFragment
    __typename
  }
  __typename
}

fragment PriceFieldsFragment on DisplayPrice {
  unit
  formattedAmount
  amount
  __typename
}

fragment SponsoredTrackingUrlFragment on SponsoredTrackingUrl {
  eventType
  url
  __typename
}

fragment SponsoredContextFragment on SponsoredEntityContext {
  adRequestId
  adServerLineItemId
  source
  hrmLineItemId
  trackingUrls {
    ...SponsoredTrackingUrlFragment
    __typename
  }
  __typename
}

fragment ProductAvailabilityFragment on Product {
  availability {
    schedule
    unavailabilityReasons {
      ... on ScheduledBlackout {
        title
        message
        __typename
      }
      ... on Outage {
        title
        message
        __typename
      }
      ... on AlcoholDeliveryUnavailableAtAddress {
        title
        message
        __typename
      }
      ... on LeadTime {
        title
        message
        __typename
      }
      __typename
    }
    __typename
  }
  __typename
}

fragment CheckoutStepRequiredFieldsFragment on Cart {
  price {
    preTaxTotal {
      amount
      __typename
    }
    subtotal {
      amount
      __typename
    }
    retailSubtotal {
      amount
      __typename
    }
    savings {
      amount {
        amount
        __typename
      }
      __typename
    }
    totalDiscounts {
      amount
      __typename
    }
    retailDiscountTotal {
      amount
      __typename
    }
    saleDiscountTotal {
      amount
      __typename
    }
    __typename
  }
  items {
    itemPrice {
      listPrice {
        amount
        __typename
      }
      discountAmount {
        amount
        __typename
      }
      __typename
    }
    product {
      id
      storeId
      shoppingContext
      brand {
        isOwnBrand
        name
        __typename
      }
      fullCategoryHierarchy
      showCouponFlag
      onAd
      productPlacementContext {
        ... on SponsoredEntityContext {
          adRequestId
          __typename
        }
        ... on CrossSellProductContext {
          description
          __typename
        }
        __typename
      }
      pastPurchaseInfo {
        lastPurchaseDate
        __typename
      }
      __typename
    }
    coupons {
      id
      completionProgress: completionProgressV2 @include(if: $userIsLoggedIn) {
        completionState
        __typename
      }
      __typename
    }
    __typename
  }
  __typename
}
"""

COUPON_CLIP_MUTATION = """mutation CouponClip(
  $id: Int
  $userIsLoggedIn: Boolean! = true
  $cartParameters: CartParametersInput
) {
  clip(id: $id, cartParameters: $cartParameters) {
    ... on CouponV2 {
      ...CouponClipButtonFragment
      __typename
    }
    ...ErrorFragment
    __typename
  }
}

fragment ErrorFragment on CouponQuery {
  ... on SavingsUnknownError {
    code
    message
    timestamp
    __typename
  }
  ... on SavingsInvalidRequestError {
    code
    message
    timestamp
    __typename
  }
  ... on SavingsInvalidCouponError {
    code
    message
    timestamp
    __typename
  }
  ... on SavingsExpiredCouponError {
    code
    message
    timestamp
    __typename
  }
  ... on SavingsStoreMismatchError {
    code
    message
    timestamp
    __typename
  }
  ... on SavingsTargetMismatchError {
    code
    message
    timestamp
    __typename
  }
  ... on SavingsAnonymousTargetMismatchError {
    code
    message
    timestamp
    __typename
  }
  __typename
}

fragment CouponClipButtonFragment on CouponV2 {
  id
  description
  type
  clippedStatus @include(if: $userIsLoggedIn)
  redemptionAvailability
  redemptionStatus @include(if: $userIsLoggedIn)
  redemptionLimit
  printStatuses
  marketingType
  justForYou @include(if: $userIsLoggedIn)
  groupDetails {
    groupId
    __typename
  }
  ...CompletionProgressFragment
  __typename
}

fragment CompletionProgressFragment on CouponV2 {
  id
  completionProgress: completionProgressV2 @include(if: $userIsLoggedIn) {
    completionState
    ...CompletionProgressBuy
    ...CompletionProgressReward
    __typename
  }
  redemptionAvailability
  reward {
    __typename
  }
  __typename
}

fragment CompletionProgressBuy on CompletionProgressV2 {
  buyCompletion: buy {
    percentage
    remaining {
      ... on CompletionDollarAmountRemaining {
        amount
        __typename
      }
      ... on CompletionQuantityRemaining {
        quantity
        __typename
      }
      __typename
    }
    __typename
  }
  __typename
}

fragment CompletionProgressReward on CompletionProgressV2 {
  rewardCompletion: reward {
    percentage
    remaining {
      ... on CompletionDollarAmountRemaining {
        amount
        __typename
      }
      ... on CompletionQuantityRemaining {
        quantity
        __typename
      }
      __typename
    }
    __typename
  }
  __typename
}"""

GRAPHQL_QUERIES = {
    "cartEstimated": CART_ESTIMATED_QUERY,
    "cartItemV2": CART_ITEM_V2_MUTATION,
    "CouponClip": COUPON_CLIP_MUTATION,
}
