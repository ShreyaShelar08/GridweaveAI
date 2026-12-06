// The three "View as" roles. `slug` is the first part of the URL: /seller, /buyer, /admin
export const ROLES = {
  seller: { slug: 'seller', label: 'Solar Plant Owner', portal: 'SOLAR PLANT OWNER PORTAL' },
  buyer: { slug: 'buyer', label: 'Energy Buyer', portal: 'ENERGY BUYER PORTAL' },
  admin: { slug: 'admin', label: 'Admin', portal: 'ADMIN PORTAL' },
};

export const ROLE_LIST = Object.values(ROLES);
